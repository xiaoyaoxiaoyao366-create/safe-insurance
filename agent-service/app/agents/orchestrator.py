from langchain_core.messages import AIMessage, BaseMessage
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.types import Command
from app.core.logging import get_logger
from .intent_router import intent_router
from .chitchat import init_chitchat_agent
from .insurance_advisor import init_insurance_advisor

from .schemas import InsuranceAgentState,Intent
logger = get_logger(__name__)

# 1.定义节点
# 1.1 意图识别节点
def router_node(state:InsuranceAgentState):
    # 获取上一轮的路由结果
    previous_workflow = state.get("active_workflow","")

    # 获取用户本轮的信息
    messages = state['messages']
    # 准备上下文
    previous_ai_message = find_previous_ai_message(messages)
    context = f"上一轮工作流：{previous_workflow}\n上一轮AI回复的消息{previous_ai_message}"

    # 调用路由工具计算路由
    result = intent_router.route(messages[-1].text,context)

    if isinstance(result,str):
        # 当前识别出的是寒暄，直接返回固定结果
        return Command(
            update = {
                "active_workflow": "chitchat",
                "previous_workflow": previous_workflow,
                "messages": [AIMessage(content = result)],
            },
            goto = END
        )

    return Command(
        update = {
            "active_workflow": result.intent,
            "previous_workflow": previous_workflow,
        },
        goto = result.intent
    )

def find_previous_ai_message(messages: list[BaseMessage]) -> str:
    """查找本轮用户消息之前最近一条可展示的AI回复"""

    for message in reversed(messages[:-1]):
        # 跳过非AIMessage
        if not isinstance(message, AIMessage):
            continue
        # 跳过工具消息
        if message.tool_calls:
            continue
        # 如果是正常AIMessage，直接返回
        if message.text:
            return message.text
    # 如果是空消息
    return ""

# # 1.2 保险方案推荐和咨询节点
# def recommendation_node(state:InsuranceAgentState):
#     return {"messages":[AIMessage("保险方案推荐功能尚未完成")]}

# 1.3 理赔咨询节点
def claim_node(state:InsuranceAgentState):
    return {"messages":[AIMessage("理赔咨询功能尚未完成")]}

# # 1.4 闲聊节点
# def chitchat_node(state:InsuranceAgentState):
#     return {"messages":[AIMessage("哈哈哈，你又来啦，欢迎来到安心保商城，今天聊点啥？")]}

# 1.5 人工节点
def human_handoff_node(state:InsuranceAgentState):
    return {"messages":[AIMessage("你的请求已转人工，请耐心等待。")]}
# 1.5 人工节点
def fallback_node(state:InsuranceAgentState):
    return {"messages":[AIMessage("我暂时无法理解您的意思")]}


# 2.创建Graph，用Edge连接Node
def init_insurance_agent(checkpointer):
    builder = StateGraph(InsuranceAgentState)


    builder.add_node("route",router_node)
    builder.add_node("recommendation_plan",init_insurance_advisor())
    builder.add_node("claim",claim_node)
    builder.add_node("chitchat",init_chitchat_agent())
    builder.add_node("human_handoff",human_handoff_node)
    builder.add_node("fallback",fallback_node)

    builder.add_edge(START,"route")

    builder.add_edge("recommendation_plan",END)
    builder.add_edge("claim",END)
    builder.add_edge("chitchat",END)
    builder.add_edge("human_handoff",END)
    builder.add_edge("fallback",END)

    logger.info("保险顾问Agent初始化成功~✅️")

    return builder.compile(checkpointer=checkpointer)
