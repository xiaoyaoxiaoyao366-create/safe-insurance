from uuid import UUID

from fastapi import APIRouter, Depends ,Header,Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from .schemas import ChatThreadResponse, ChatThreadCreate, ChatHistoryResponse
from .service import ChatThreadService
from ...infra.database import get_session

router = APIRouter(prefix = "/api/v1/chat-threads", tags = ["会话管理的接口"])

def get_service(
        request: Request,
        session:AsyncSession = Depends(get_session)
):
    agent = request.app.state.insurance_agent
    return ChatThreadService(session,agent)

@router.post("",response_model = ChatThreadResponse)
async def create_chat_thread(
        request:ChatThreadCreate,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service:ChatThreadService = Depends(get_service)
):
    """ 创建会话 """
    return await service.add(user_id,request.title)

@router.get("",response_model = list[ChatThreadResponse])
async def list_by_user(
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_service)
):
    """ 查询会话列表 """
    return await service.list_by_user_id(user_id)

@router.patch("/{thread_id}",response_model = ChatThreadResponse)
async def rename(
        thread_id:UUID,
        request:ChatThreadCreate,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service:ChatThreadService = Depends(get_service)
):
    """ 重命名会话 """
    return await service.rename(user_id,thread_id,request.title)

from fastapi import Response, status


@router.delete(
    "/{thread_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_chat_thread(
    thread_id: UUID,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatThreadService = Depends(get_service),
) -> Response:
    """删除指定会话"""

    await service.delete(thread_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{thread_id}/messages",response_model = ChatHistoryResponse)
async def rename(
        thread_id:UUID,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service:ChatThreadService = Depends(get_service)
):
    """ 查询当前用户的指定会话 """
    return await service.get_chat_history(user_id,thread_id)

from fastapi import Response, status