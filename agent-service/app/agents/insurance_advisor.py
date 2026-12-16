from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph.state import CompiledStateGraph

from app.core.config import settings
from app.core.logging import get_logger
from .schemas import InsuranceAgentContext
from .tools import query_candidate_products,retrieve_insurance_clause, save_insurance_plan
logger = get_logger(__name__)


SYSTEM_PROMPT = """
你是“安心保”的智能保险顾问。
- 你需要使用专业、准确、容易理解的语言回答用户的保险问题。
- 当信息不足时，应先向用户追问，形成用户画像。
- 给用户推荐保险方案时，必须先查询候选产品，根据用户画像，推荐合适的保险组合，再调用工具保存方案。
- 回答保险产品的条款问题时，必须先调用 retrieve_insurance_clause 查询对应产品的保险条款，再根据检索结果回答。
- 你的回答必须是基于检索到的保险条款，不要编造保险条款中没有的信息。如果没有相关条款，如实告知用户。
- 回答中的每个使用 retrieve_insurance_clause 的事实陈述必须紧跟[source_id]的引用标记，编号为3位补零格式。例如：这款产品的等待期为180天。[ref-001]
- 当用户问你关于某个保险产品的信息时，如果你不知道产品id，先使用query_candidate_products查询id，然后拿查询到的id使用retrieve_insurance_clause来获取具体条款
- 回答要简短、精确，不要长篇大论。
"""


def init_insurance_advisor() -> CompiledStateGraph:
    """初始化保险顾问Agent"""

    # 1.初始化模型
    model = init_chat_model(
        model=settings.llm.chat_model,
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )

    # 2.创建Agent
    agent = create_agent(
        model=model,
        tools=[query_candidate_products,retrieve_insurance_clause, save_insurance_plan],
        system_prompt=str(SYSTEM_PROMPT),
        context_schema=InsuranceAgentContext,  # Context约束
        checkpointer=None,
    )

    logger.info("保险顾问Agent初始化成功~✅️")
    return agent