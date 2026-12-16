import asyncio
import sys
from pathlib import Path

# 以 `python scripts/ingest_rag.py` 方式运行时，保证能导入 app 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Windows 下 stdout 默认 GBK，日志中的 emoji（如 ✅）会触发 UnicodeEncodeError
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from langchain_milvus import BM25BuiltInFunction, Milvus
from langchain_ollama import OllamaEmbeddings
from sqlalchemy import select

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.infra.database import AsyncSessionFactory, close_database
from app.modules.product.service import ProductService
from app.rag.models import ParentChunk
from app.rag.pipeline import RAGPipeline

logger = get_logger(__name__)

def build_pipeline() -> RAGPipeline:
    # 1.初始化Embedding模型
    embeddings = OllamaEmbeddings(
        model="qwen3-embedding:0.6b",
        dimensions=1024,
    )

    # 2.初始化Milvus VectorStore（Collection不存在时自动创建）
    vector_store = Milvus(
        embedding_function=embeddings,
        collection_name="insurance_collection",
        builtin_function=BM25BuiltInFunction(analyzer_params={"type": "chinese"}),
        vector_field=["dense", "sparse"],
        connection_args={"uri": settings.rag.milvus_url},
        auto_id=True,
    )

    # 3.初始化RAG Pipeline
    return RAGPipeline(vector_store)


async def main() -> None:
    configure_logging(settings.logging.level)

    pipeline = build_pipeline()
    try:
        # 1.查询所有产品，以及已构建父块的产品ID（用于断点续跑）
        async with AsyncSessionFactory() as session:
            products = await ProductService(session).list_products()
            ingested_ids = set(
                await session.scalars(select(ParentChunk.product_id).distinct())
            )

        total = len(products)
        pending = [product for product in products if product.id not in ingested_ids]
        logger.info(
            f"共查询到 {total} 个产品，已构建 {total - len(pending)} 个，"
            f"本次待处理 {len(pending)} 个"
        )

        # 2.逐个产品解析条款、切分并写入向量库与数据库
        succeeded: list[int] = []
        failed: list[tuple[str, str]] = []
        for index, product in enumerate(pending, start=1):
            logger.info(f"[{index}/{len(pending)}] 正在处理：{product.name}")
            try:
                await pipeline.ingest(product)
                succeeded.append(product.id)
            except Exception as exc:
                logger.exception(f"产品【{product.name}】(id={product.id}) 处理失败")
                failed.append((product.name, str(exc)))

        # 3.输出汇总
        logger.info(
            f"本次处理完成：成功 {len(succeeded)} 个，失败 {len(failed)} 个，"
            f"跳过已构建 {total - len(pending)} 个"
        )
        for name, error in failed:
            logger.error(f"失败产品：{name} -> {error}")

        if failed:
            raise SystemExit(1)
    finally:
        pipeline.close()
        await close_database()


if __name__ == "__main__":
    asyncio.run(main())
