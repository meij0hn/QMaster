from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.domains.auth import service
from app.domains.auth.dependencies import get_current_user
from app.domains.auth.schemas import (
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    TokenResponse,
)
from app.domains.backoffice.models import UserPortal

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, session: AsyncSession = Depends(get_session)):
    return await service.login(session, payload.username, payload.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, session: AsyncSession = Depends(get_session)):
    return await service.refresh(session, payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    user: UserPortal = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await service.logout(session, user)
    return MessageResponse(message="Logout berhasil")
