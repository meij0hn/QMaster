from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import decode_access_token
from app.domains.backoffice.models import Privilege, RolePrivilege, UserPortal, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_session),
) -> UserPortal:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Token tidak valid atau kedaluwarsa",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise unauthorized

    user = await session.get(UserPortal, int(payload["sub"]))
    if user is None or user.is_deleted:
        raise unauthorized
    # Single-session revocation: jti harus cocok dengan yang tersimpan (di-clear saat logout)
    if user.token != payload.get("jti"):
        raise unauthorized
    return user


async def authorize(
    request: Request,
    user: UserPortal = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UserPortal:
    """Cek granular: role user harus punya privilege dengan method+endpoint route ini."""
    route = request.scope.get("route")
    path_template = getattr(route, "path", request.url.path)

    stmt = (
        select(Privilege.id)
        .join(RolePrivilege, RolePrivilege.privilege_id == Privilege.id)
        .join(UserRole, UserRole.role_id == RolePrivilege.role_id)
        .where(
            UserRole.user_id == user.id,
            Privilege.endpoint == path_template,
            Privilege.method == request.method,
            Privilege.is_deleted.is_not(True),
        )
        .limit(1)
    )
    if (await session.execute(stmt)).scalar_one_or_none() is None:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Anda tidak memiliki akses untuk aksi ini"
        )
    return user
