from datetime import datetime
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.domains.backoffice.models import (
    PasswordHistory,
    Privilege,
    Role,
    RolePrivilege,
    UserPortal,
    UserRole,
)
from app.domains.backoffice.schemas import (
    PrivilegeResponse,
    RoleBrief,
    RoleCreate,
    UserCreate,
    UserDetailResponse,
    UserUpdate,
)


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
async def list_users(
    session: AsyncSession,
    branch_code: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> list[UserPortal]:
    stmt = select(UserPortal).where(UserPortal.is_deleted.is_not(True))
    if branch_code:
        stmt = stmt.where(UserPortal.branch_code == branch_code)
    stmt = stmt.order_by(UserPortal.id).offset(skip).limit(limit)
    return list((await session.execute(stmt)).scalars().all())


async def get_user(session: AsyncSession, user_id: int) -> UserPortal:
    user = await session.get(UserPortal, user_id)
    if user is None or user.is_deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pengguna tidak ditemukan")
    return user


async def _get_user_roles(session: AsyncSession, user_id: int) -> list[Role]:
    stmt = (
        select(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, Role.is_deleted.is_not(True))
        .order_by(Role.id)
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_user_detail(session: AsyncSession, user_id: int) -> UserDetailResponse:
    user = await get_user(session, user_id)
    roles = await _get_user_roles(session, user_id)
    detail = UserDetailResponse.model_validate(user)
    detail.roles = [RoleBrief.model_validate(r) for r in roles]
    return detail


async def create_user(
    session: AsyncSession, payload: UserCreate, created_by: str
) -> UserPortal:
    duplicate = await session.execute(
        select(UserPortal.id).where(
            func.lower(UserPortal.username) == payload.username.lower(),
            UserPortal.is_deleted.is_not(True),
        )
    )
    if duplicate.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username sudah digunakan")

    hashed = hash_password(payload.password)
    user = UserPortal(
        username=payload.username,
        password=hashed,
        email=payload.email,
        fullname=payload.fullname,
        phone_number=payload.phone_number,
        gender=payload.gender,
        identification_type=payload.identification_type,
        identification_number=payload.identification_number,
        branch_code=payload.branch_code,
        user_type=payload.user_type,
        user_status="ACTIVE",
        is_active=True,
        is_waiting_approval=False,
        first_login=1,
        failed_login_attempt=0,
        created_by=created_by,
    )
    session.add(user)
    await session.flush()

    session.add(
        PasswordHistory(user_id=user.id, value=hashed, created_by=created_by)
    )
    for role_id in payload.role_ids:
        session.add(UserRole(user_id=user.id, role_id=role_id))

    await session.commit()
    await session.refresh(user)
    return user


async def update_user(
    session: AsyncSession, user_id: int, payload: UserUpdate, modified_by: str
) -> UserPortal:
    user = await get_user(session, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    user.modified_by = modified_by
    user.modified_date = datetime.now()
    await session.commit()
    await session.refresh(user)
    return user


async def delete_user(session: AsyncSession, user_id: int, deleted_by: str) -> None:
    user = await get_user(session, user_id)
    user.is_deleted = True
    user.deleted_date = datetime.now()
    user.is_active = False
    user.token = None
    user.refresh_token = None
    user.modified_by = deleted_by
    user.modified_date = datetime.now()
    await session.commit()


async def assign_roles(
    session: AsyncSession, user_id: int, role_ids: list[int]
) -> list[Role]:
    await get_user(session, user_id)

    existing_roles = await session.execute(
        select(Role.id).where(Role.id.in_(role_ids), Role.is_deleted.is_not(True))
    )
    found_ids = set(existing_roles.scalars().all())
    missing = set(role_ids) - found_ids
    if missing:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Role tidak ditemukan: {sorted(missing)}"
        )

    current = await session.execute(select(UserRole).where(UserRole.user_id == user_id))
    for user_role in current.scalars().all():
        await session.delete(user_role)
    for role_id in role_ids:
        session.add(UserRole(user_id=user_id, role_id=role_id))

    await session.commit()
    return await _get_user_roles(session, user_id)


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
async def list_roles(session: AsyncSession) -> list[Role]:
    stmt = select(Role).where(Role.is_deleted.is_not(True)).order_by(Role.id)
    return list((await session.execute(stmt)).scalars().all())


async def create_role(
    session: AsyncSession, payload: RoleCreate, created_by: str
) -> Role:
    duplicate = await session.execute(
        select(Role.id).where(Role.name == payload.name, Role.is_deleted.is_not(True))
    )
    if duplicate.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Nama role sudah digunakan")

    role = Role(
        name=payload.name,
        description=payload.description,
        user_type=payload.user_type,
        is_active=True,
        is_waiting_approval=False,
        created_by=created_by,
    )
    session.add(role)
    await session.flush()

    for privilege_id in payload.privilege_ids:
        session.add(RolePrivilege(role_id=role.id, privilege_id=privilege_id))

    await session.commit()
    await session.refresh(role)
    return role


# ---------------------------------------------------------------------------
# Privileges
# ---------------------------------------------------------------------------
def _build_privilege_tree(privileges: list[Privilege]) -> list[PrivilegeResponse]:
    nodes = {p.id: PrivilegeResponse.model_validate(p) for p in privileges}
    roots: list[PrivilegeResponse] = []
    for node in nodes.values():
        if node.parent_id and node.parent_id in nodes:
            nodes[node.parent_id].children.append(node)
        else:
            roots.append(node)
    return roots


async def list_privileges_for_user(
    session: AsyncSession, user: UserPortal
) -> list[PrivilegeResponse]:
    """Privilege/menu milik role user, disusun sebagai tree untuk sidebar."""
    stmt = (
        select(Privilege)
        .join(RolePrivilege, RolePrivilege.privilege_id == Privilege.id)
        .join(UserRole, UserRole.role_id == RolePrivilege.role_id)
        .where(UserRole.user_id == user.id, Privilege.is_deleted.is_not(True))
        .order_by(Privilege.order, Privilege.id)
        .distinct()
    )
    privileges = list((await session.execute(stmt)).scalars().all())
    return _build_privilege_tree(privileges)
