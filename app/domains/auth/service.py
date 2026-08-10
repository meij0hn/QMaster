from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import settings
from app.domains.auth.schemas import TokenResponse
from app.domains.backoffice.models import UserPortal

MAX_FAILED_LOGIN_ATTEMPT = 5


async def get_user_by_username(
    session: AsyncSession, username: str
) -> Optional[UserPortal]:
    stmt = select(UserPortal).where(
        func.lower(UserPortal.username) == username.lower(),
        UserPortal.is_deleted.is_not(True),
    )
    return (await session.execute(stmt)).scalar_one_or_none()


def _issue_tokens(user: UserPortal) -> TokenResponse:
    jti = security.new_jti()
    refresh_token = security.new_refresh_token()
    expire_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)

    user.token = jti
    user.refresh_token = refresh_token
    user.expire_refresh_token = int(expire_at.timestamp())

    access_token = security.create_access_token(user.id, user.user_type, jti)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        first_login=bool(user.first_login),
    )


async def login(session: AsyncSession, username: str, password: str) -> TokenResponse:
    invalid_credentials = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Username atau password salah"
    )

    user = await get_user_by_username(session, username)
    if user is None or not user.password:
        raise invalid_credentials
    if user.is_active is False:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Akun tidak aktif")
    if (user.failed_login_attempt or 0) >= MAX_FAILED_LOGIN_ATTEMPT:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Akun terkunci karena terlalu banyak percobaan login gagal",
        )

    if not security.verify_password(password, user.password):
        user.failed_login_attempt = (user.failed_login_attempt or 0) + 1
        user.failed_login_last_date = datetime.now()
        await session.commit()
        raise invalid_credentials

    tokens = _issue_tokens(user)
    user.failed_login_attempt = 0
    user.success_login_last_date = datetime.now()
    await session.commit()
    return tokens


async def refresh(session: AsyncSession, refresh_token: str) -> TokenResponse:
    invalid_token = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Refresh token tidak valid atau kedaluwarsa"
    )

    stmt = select(UserPortal).where(
        UserPortal.refresh_token == refresh_token,
        UserPortal.is_deleted.is_not(True),
    )
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise invalid_token

    now_epoch = int(datetime.now(timezone.utc).timestamp())
    if not user.expire_refresh_token or user.expire_refresh_token < now_epoch:
        raise invalid_token

    tokens = _issue_tokens(user)
    await session.commit()
    return tokens


async def logout(session: AsyncSession, user: UserPortal) -> None:
    user.token = None
    user.refresh_token = None
    user.expire_refresh_token = None
    await session.commit()
