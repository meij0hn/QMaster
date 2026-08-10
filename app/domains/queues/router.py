from datetime import date
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.domains.auth.dependencies import authorize
from app.domains.backoffice.models import UserPortal
from app.domains.queues import service
from app.domains.queues.realtime import display_manager
from app.domains.queues.schemas import (
    CallRequest,
    DisplayResponse,
    QueueResponse,
    TicketPrintRequest,
    TicketResponse,
)

router = APIRouter(prefix="/queues", tags=["Queue Operations"])


@router.post("/print", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def print_ticket(
    payload: TicketPrintRequest,
    session: AsyncSession = Depends(get_session),
):
    """Public — dipakai mesin cetak tiket."""
    return await service.print_ticket(session, payload.branch_code)


@router.get("", response_model=list[QueueResponse])
async def list_queues(
    branch_code: str = Query(...),
    queue_status: Optional[str] = Query(default=None, alias="status"),
    queue_date: Optional[date] = Query(default=None),
    _: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.list_queues(session, branch_code, queue_status, queue_date)


@router.put("/{queue_id}/call", response_model=QueueResponse)
async def call_queue(
    queue_id: int,
    payload: CallRequest,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.call_queue(
        session, queue_id, payload.counter_number, current_user
    )


@router.put("/{queue_id}/confirm", response_model=QueueResponse)
async def confirm_queue(
    queue_id: int,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.confirm_queue(session, queue_id, current_user)


@router.get("/display", response_model=DisplayResponse)
async def get_display(
    branch_code: str = Query(...),
    session: AsyncSession = Depends(get_session),
):
    """Public — polling data layar antrian."""
    return await service.get_display(session, branch_code)


@router.websocket("/display/ws")
async def display_websocket(
    websocket: WebSocket,
    branch_code: str = Query(...),
    session: AsyncSession = Depends(get_session),
):
    """Public — push realtime ke layar antrian; kirim snapshot awal saat connect."""
    await display_manager.connect(branch_code, websocket)
    try:
        display = await service.get_display(session, branch_code)
        await websocket.send_json(
            {"event": "DISPLAY_SNAPSHOT", "data": display.model_dump(mode="json")}
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        display_manager.disconnect(branch_code, websocket)
