from typing import Annotated

from fastapi import APIRouter, Depends, Request, Header
from fastapi.sse import EventSourceResponse,ServerSentEvent
from sqlalchemy.ext.asyncio import AsyncSession

from .schema import ChatRequest
from .service import ChatService
from ...infra.database import get_session

def get_chat_service(
        http_request: Request,
        session:AsyncSession = Depends(get_session)):
    # 1.创建ChatService
    insurance_agent = http_request.app.state.insurance_agent
    return ChatService(session, insurance_agent)

router = APIRouter(prefix="/api/v1/chat",tags=["与AI对话的接口"])

@router.post("",response_class=EventSourceResponse)
async def chat(
        request:ChatRequest,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatService = Depends(get_chat_service)
):
    async for sse in service.chat_stream(user_id,request):
        yield sse
