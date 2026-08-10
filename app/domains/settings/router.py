from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.domains.auth.dependencies import authorize, get_current_user
from app.domains.backoffice.models import UserPortal
from app.domains.settings import service
from app.domains.settings.schemas import QueueSettingsResponse, QueueSettingsUpdate

router = APIRouter(prefix="/settings", tags=["Queue Settings"])


@router.get("", response_model=QueueSettingsResponse)
async def get_settings(
    branch_code: str = Query(...),
    _: UserPortal = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await service.get_settings(session, branch_code)


@router.put("", response_model=QueueSettingsResponse)
async def update_settings(
    payload: QueueSettingsUpdate,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.upsert_settings(
        session, payload, modified_by=current_user.username
    )
