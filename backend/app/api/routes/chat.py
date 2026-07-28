import asyncio
import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.agent.context import AgentRuntimeContext
from app.agent.react_agent import ReactAgent
from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import AppError
from app.schemas.chat import ChatRequest
from app.services.vehicle_service import VehicleService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["智能助手"])


def sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


@router.post("/stream")
async def stream_chat(
    data: ChatRequest,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> StreamingResponse:
    if data.vehicle_id is not None:
        VehicleService(db).get(current_user.id, data.vehicle_id)
    context = AgentRuntimeContext(
        user_id=current_user.id,
        db=db,
        vehicle_id=data.vehicle_id,
        latitude=data.latitude,
        longitude=data.longitude,
        accuracy=data.accuracy,
        manual_city=data.manual_city,
        report=False,
    )

    async def events() -> AsyncIterator[str]:
        try:
            async for event, payload in ReactAgent(context).stream_events(data.message):
                if await request.is_disconnected():
                    logger.info("SSE 客户端已断开 user_id=%s", current_user.id)
                    return
                yield sse(event, payload)
            yield sse("done", {"ok": True})
        except asyncio.CancelledError:
            logger.info("SSE 生成任务取消 user_id=%s", current_user.id)
            raise
        except AppError as exc:
            logger.exception("SSE Agent 业务异常 user_id=%s", current_user.id)
            yield sse("error", {"message": exc.message})
            yield sse("done", {"ok": False})
        except Exception:
            logger.exception("SSE Agent 异常 user_id=%s", current_user.id)
            yield sse("error", {"message": "智能助手暂时不可用，请稍后重试"})
            yield sse("done", {"ok": False})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
