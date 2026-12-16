from langchain_milvus import Milvus
from .repository import ParentChunkRepository
from pymilvus import Function, FunctionType

from ..infra.database import AsyncSessionFactory


def create_cross_encoder_ranker(query: str):
    return Function(
        name="dashscope_semantic_ranker",    # ranker名词，唯一即可
        input_field_names=["text"],          # 原始文档字段（langchain_milvus 将正文存于 text 字段）
        function_type=FunctionType.RERANK,   # ranker类型，这里是固定值
        params={
            "reranker": "model",             # rerank类型，基于模型rerank，也就是cross-encoder
            "provider": "ali",               # rerank模型提供者
            "model_name": "gte-rerank-v2",   # rerank模型名称
            "queries": [query],              # 查询条件
            "max_client_batch_size": 5,      # 单批次中处理的文档最大数量
        },
    )

# 定义agent从数据库检索父块的方法
class ParentChunkRetriever:
    def __init__(self,vector_store: Milvus):
        self._vector_store = vector_store

    # 1.混合检索，召回子块
    async def retrieve(self,query,k:int,product_id):
        child_chunks = await self._vector_store.asimilarity_search(
            query,
            k = k,       # 返回得分最高的k条
            fetch_k = 10,# 初筛时返回文档的数量
            expr=f"product_id == {product_id}",
            reranker =create_cross_encoder_ranker(query)
        )

        # 2.从子块中拿到parent_id, 并且去重
        parent_ids = list(
            dict.fromkeys(
                child.metadata.get("parent_id") for child in child_chunks
            )
        )

        if not parent_ids:
            return []

        # 3.根据parent_id批量查询父块
        async with AsyncSessionFactory() as session:
            repository = ParentChunkRepository(session)
            parent_chunks = await repository.query_by_ids(parent_ids)

        # 4.按照子块召回顺序组装父文档

        # 4.1.先组装dict[parent_id, parent_chunk]
        parent_chunk_map = {
            str(parent.id): parent
            for parent in parent_chunks
        }
        # 4.2.按照召回的parent_ids顺序遍历，再到dict中拿到parent
        return [
            parent_chunk_map[parent_id]  # 推导式的结果
            for parent_id in parent_ids  # 推导式数据来源
        ]
