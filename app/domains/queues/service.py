import base64
import uuid
from datetime import date, datetime
from io import BytesIO
from typing import Optional

import qrcode
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.backoffice.models import UserPortal
from app.domains.queues.models import Queue
from app.domains.queues.realtime import display_manager
from app.domains.queues.schemas import (
    DisplayResponse,
    QueueResponse,
    TicketResponse,
)
from app.domains.settings import service as settings_service

DEFAULT_QUEUE_PREFIX = "A"
STATUS_WAITING = "WAITING"
STATUS_CALLED = "CALLED"
STATUS_CONFIRMED = "CONFIRMED"


def _qr_code_base64(value: str) -> str:
    image = qrcode.make(value)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


async def _broadcast_display(session: AsyncSession, branch_code: str) -> None:
    display = await get_display(session, branch_code)
    await display_manager.broadcast(
        branch_code, {"event": "DISPLAY_UPDATED", "data": display.model_dump(mode="json")}
    )


async def print_ticket(session: AsyncSession, branch_code: str) -> TicketResponse:
    await settings_service.get_branch(session, branch_code)
    queue_settings = await settings_service.find_settings(session, branch_code)
    prefix = (queue_settings.queue_prefix if queue_settings else None) or DEFAULT_QUEUE_PREFIX

    today = date.today()
    count_stmt = select(func.count(Queue.id)).where(
        Queue.branch_code == branch_code, Queue.queue_date == today
    )
    sequence = (await session.execute(count_stmt)).scalar_one() + 1

    queue = Queue(
        queue_number=f"{prefix}-{sequence:03d}",
        queue_date=today,
        branch_code=branch_code,
        ticket_code=uuid.uuid4().hex,
        status=STATUS_WAITING,
        created_by="TICKET-MACHINE",
    )
    session.add(queue)
    await session.commit()
    await session.refresh(queue)

    await _broadcast_display(session, branch_code)

    ticket = TicketResponse.model_validate(queue)
    ticket.qr_code_base64 = _qr_code_base64(queue.ticket_code)
    if queue_settings:
        ticket.show_title = queue_settings.show_title
        ticket.logo_path = queue_settings.logo_path
    return ticket


async def list_queues(
    session: AsyncSession,
    branch_code: str,
    queue_status: Optional[str] = None,
    queue_date: Optional[date] = None,
) -> list[Queue]:
    stmt = select(Queue).where(
        Queue.branch_code == branch_code,
        Queue.queue_date == (queue_date or date.today()),
        Queue.is_deleted.is_not(True),
    )
    if queue_status:
        stmt = stmt.where(Queue.status == queue_status.upper())
    stmt = stmt.order_by(Queue.id)
    return list((await session.execute(stmt)).scalars().all())


async def _get_queue(session: AsyncSession, queue_id: int) -> Queue:
    queue = await session.get(Queue, queue_id)
    if queue is None or queue.is_deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Antrian tidak ditemukan")
    return queue


async def call_queue(
    session: AsyncSession, queue_id: int, counter_number: int, user: UserPortal
) -> Queue:
    queue = await _get_queue(session, queue_id)
    if queue.status == STATUS_CONFIRMED:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Antrian sudah selesai dilayani"
        )

    queue.status = STATUS_CALLED
    queue.called_date = datetime.now()
    queue.called_by = user.username
    queue.counter_number = counter_number
    queue.modified_by = user.username
    queue.modified_date = datetime.now()
    await session.commit()
    await session.refresh(queue)

    await _broadcast_display(session, queue.branch_code)
    return queue


async def confirm_queue(
    session: AsyncSession, queue_id: int, user: UserPortal
) -> Queue:
    queue = await _get_queue(session, queue_id)
    if queue.status != STATUS_CALLED:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Antrian hanya bisa dikonfirmasi setelah dipanggil",
        )

    queue.status = STATUS_CONFIRMED
    queue.confirmed_date = datetime.now()
    queue.modified_by = user.username
    queue.modified_date = datetime.now()
    await session.commit()
    await session.refresh(queue)

    await _broadcast_display(session, queue.branch_code)
    return queue


async def get_display(session: AsyncSession, branch_code: str) -> DisplayResponse:
    queue_settings = await settings_service.find_settings(session, branch_code)
    today = date.today()

    called_stmt = (
        select(Queue)
        .where(
            Queue.branch_code == branch_code,
            Queue.queue_date == today,
            Queue.status == STATUS_CALLED,
            Queue.is_deleted.is_not(True),
        )
        .order_by(Queue.called_date.desc())
    )
    called = list((await session.execute(called_stmt)).scalars().all())

    waiting = await list_queues(session, branch_code, STATUS_WAITING, today)

    return DisplayResponse(
        branch_code=branch_code,
        show_title=queue_settings.show_title if queue_settings else None,
        logo_path=queue_settings.logo_path if queue_settings else None,
        current=QueueResponse.model_validate(called[0]) if called else None,
        waiting=[QueueResponse.model_validate(q) for q in waiting],
        last_called=[QueueResponse.model_validate(q) for q in called[:5]],
    )
