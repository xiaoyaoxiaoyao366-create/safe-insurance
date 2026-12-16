from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import ChatThread


class ChatThreadRepository:
    def __init__(self,session:AsyncSession):
        self.session = session

    async def delete(self, chat_thread: ChatThread) -> None:
        await self.session.delete(chat_thread)

    async def add(self,chat_thread:ChatThread) -> None:
        self.session.add(chat_thread)

    async def list_by_user_id(self,user_id:int):
        """ 根据 user_id 查询会话 """
        threads = await self.session.scalars(
            select(ChatThread)
            .where(ChatThread.user_id == user_id)
            .order_by(
                ChatThread.updated_at.desc(),
                ChatThread.created_at.desc(),
            )
        )
        return threads.all()

    async def required_owner(self,user_id:int,id:str):
        """校验指定会话是否属于指定用户"""
        return await self .session.scalar(
            select(ChatThread)
            .where(ChatThread.id == id,ChatThread.user_id == user_id)
        )

