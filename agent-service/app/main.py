import sys

import uvicorn
from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse

from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging,get_logger
from app.agents.orchestrator import init_insurance_agent

# 日志配置
configure_logging(settings.logging.level)

# 获取日志记录器
logger = get_logger(__name__)


# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】应用启动中...")
    from app.infra.database import check_database, close_database
    from app.infra.checkpointer import init_checkpointer,close_checkpointer
    from app.rag import close_rag # 只要导入代码执行，pipeline中的代码就会执行
    try:
        # 1.初始化数据库连接池
        await check_database()
        # 2.初始化checkpointer
        checkpointer = await init_checkpointer()
        # 3.初始化agent,并将其保存在FastAPI的全局state中，一切进入FastAPI的请求都共享这个State
        app.state.insurance_agent = init_insurance_agent(checkpointer)
        yield
    finally:
        logger.info("应用关闭中... ")
        # 4.关闭rag资源
        close_rag()
        # 5.关闭数据库连接池
        await close_database()
        # 6.关闭checkpointer
        await close_checkpointer()


app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan,
)

from app.modules.product.router import router as product_router
from app.modules.chat_threads.router import router as chat_thread_router
from app.modules.chat.router import router as chat_router

app.include_router(product_router)

app.include_router(chat_router)

app.include_router(chat_thread_router)

# 测试接口，健康检查
@app.get('/healthy')
async def healthy () -> dict:
    logger.info ("健康检测接口正常调用")
    return {'status': 'ok'}

# 统一处理异常信息，发现是ChatThreadNotFoundError，返回对应的错误状态码和错误信息
@app.exception_handler(ApplicationError)
def handle_exception(request: Request, exc: ApplicationError):
    logger.error(f"处理异常, 请求路径: {request.url}, 异常信息: {exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message":exc.message
        }
    )

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop= "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )