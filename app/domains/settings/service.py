from datetime import datetime
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.settings.models import Branch, QueueSettings
from app.domains.settings.schemas import QueueSettingsUpdate


async def get_branch(session: AsyncSession, branch_code: str) -> Branch:
    stmt = select(Branch).where(
        Branch.branch_code == branch_code, Branch.is_deleted.is_not(True)
    )
    branch = (await session.execute(stmt)).scalar_one_or_none()
    if branch is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cabang tidak ditemukan")
    return branch


async def find_settings(
    session: AsyncSession, branch_code: str
) -> Optional[QueueSettings]:
    stmt = select(QueueSettings).where(
        QueueSettings.branch_code == branch_code,
        QueueSettings.is_deleted.is_not(True),
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_settings(session: AsyncSession, branch_code: str) -> QueueSettings:
    queue_settings = await find_settings(session, branch_code)
    if queue_settings is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Konfigurasi antrian tidak ditemukan"
        )
    return queue_settings


async def upsert_settings(
    session: AsyncSession, payload: QueueSettingsUpdate, modified_by: str
) -> QueueSettings:
    await get_branch(session, payload.branch_code)

    queue_settings = await find_settings(session, payload.branch_code)
    if queue_settings is None:
        queue_settings = QueueSettings(
            branch_code=payload.branch_code, created_by=modified_by
        )
        session.add(queue_settings)

    for field, value in payload.model_dump(exclude_unset=True, exclude={"branch_code"}).items():
        setattr(queue_settings, field, value)
    queue_settings.modified_by = modified_by
    queue_settings.modified_date = datetime.now()

    await session.commit()
    await session.refresh(queue_settings)
    return queue_settings
