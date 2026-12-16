from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession
from .repository import ChatThreadRepository
from .exceptions import ChatThreadNotFoundError
from .models import ChatThread
from .schemas import ChatHistoryResponse,ChatMessageResponse

class ChatThreadService:
    def __init__(self,session:AsyncSession, agent: CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def delete(
            self,
            thread_id: str,
            user_id: int,
    ) -> None:
        async with self.session.begin():
            # 1.查询会话，看当前会话是否属于当前用户
            thread = await self.repository.required_owner(user_id,thread_id)
            if thread is None:
                raise ChatThreadNotFoundError

            # 2.删除会话中的所有历史消息(State中的快照)
            await self.agent.checkpointer.adelete_thread(thread_id)

            # 3.删除数据库中的thread_id
            await self.repository.delete(thread)

    async def add(self,user_id:int,title:str):
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            # noinspection PyArgumentList
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)
            return chat_thread

    async def list_by_user_id(self,user_id:int):
        async with self.session.begin():
            chat_threads = await self.repository.list_by_user_id(user_id)
            return chat_threads

    async def rename(self,user_id:int,id:UUID,title:str) -> ChatThread:
        async with self.session.begin():
            # 1.查询会话，校验会话是否属于当前用户
            chat_thread = await self.repository.required_owner(user_id,id)
            if not chat_thread:
                raise ChatThreadNotFoundError()
            # 2.修改标题
            chat_thread.title = title
            # 3.刷新数据
            await self.session.flush()
            await self.session.refresh(chat_thread)

            return chat_thread

    async def get_chat_history(self,user_id:int,thread_id:UUID):
        # 1.查询会话，校验会话是否属于当前用户
        chat_thread = await self.repository.required_owner(user_id, thread_id)
        if not chat_thread:
            raise ChatThreadNotFoundError()

        # 2.查询会话历史
        config:RunnableConfig = {"configurable": {"thread_id": thread_id}}
        snapshot = await self.agent.aget_state(config)
        additional_infos = snapshot.values.get("additional_info", {})

        # 3.只保留用户消息和AI消息
        messages = []
        for message in snapshot.values.get("messages", []):
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                continue

            if message.text:
                messages.append(
                    ChatMessageResponse(
                        role=role,
                        content=message.text,
                        additional_info=additional_infos.get(message.id),
                    )
                )
        # 5.处理interrupt
        interrupts = None
        if hasattr(snapshot, 'interrupts') and snapshot.interrupts:
            interrupts = snapshot.interrupts
        elif hasattr(snapshot, 'tasks') and snapshot.tasks:
            for task in snapshot.tasks:
                if hasattr(task, 'interrupts') and task.interrupts:
                    interrupts = task.interrupts
                    break

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            interrupt=interrupts[0].value if interrupts else None
        )