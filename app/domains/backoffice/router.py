from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.domains.auth.dependencies import authorize, get_current_user
from app.domains.backoffice import service
from app.domains.backoffice.models import UserPortal
from app.domains.backoffice.schemas import (
    AssignRolesRequest,
    MessageResponse,
    PrivilegeResponse,
    RoleBrief,
    RoleCreate,
    RoleResponse,
    UserCreate,
    UserDetailResponse,
    UserResponse,
    UserUpdate,
)

users_router = APIRouter(prefix="/users", tags=["User Management"])
roles_router = APIRouter(prefix="/roles", tags=["User Management"])
privileges_router = APIRouter(prefix="/privileges", tags=["User Management"])


@users_router.get("", response_model=list[UserResponse])
async def list_users(
    branch_code: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.list_users(session, branch_code, skip, limit)


@users_router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.create_user(session, payload, created_by=current_user.username)


@users_router.get("/{user_id}", response_model=UserDetailResponse)
async def get_user(
    user_id: int,
    _: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.get_user_detail(session, user_id)


@users_router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.update_user(
        session, user_id, payload, modified_by=current_user.username
    )


@users_router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: int,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    await service.delete_user(session, user_id, deleted_by=current_user.username)
    return MessageResponse(message="Pengguna berhasil dihapus")


@users_router.post("/{user_id}/roles", response_model=list[RoleBrief])
async def assign_roles(
    user_id: int,
    payload: AssignRolesRequest,
    _: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.assign_roles(session, user_id, payload.role_ids)


@roles_router.get("", response_model=list[RoleResponse])
async def list_roles(
    _: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.list_roles(session)


@roles_router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    payload: RoleCreate,
    current_user: UserPortal = Depends(authorize),
    session: AsyncSession = Depends(get_session),
):
    return await service.create_role(session, payload, created_by=current_user.username)


@privileges_router.get("", response_model=list[PrivilegeResponse])
async def list_my_privileges(
    current_user: UserPortal = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await service.list_privileges_for_user(session, current_user)
