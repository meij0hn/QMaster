"""Seed data awal Q-Master: cabang, konfigurasi antrian, role, privilege, dan admin.

Jalankan setelah `alembic upgrade head`:
    .venv/bin/python -m scripts.seed

Password admin bisa di-override via env SEED_ADMIN_PASSWORD (default: Admin#123).
"""
import asyncio
import os

from sqlalchemy import func, select

from app.core.database import async_session_maker
from app.core.security import hash_password
from app.domains.backoffice.models import (
    PasswordHistory,
    Privilege,
    Role,
    RolePrivilege,
    UserPortal,
    UserRole,
)
from app.domains.settings.models import Branch, QueueSettings

USER_TYPE = "BACKOFFICE"
BRANCH_CODE = "HO001"
ADMIN_USERNAME = "admin"

# (name, route_name, method, endpoint) — endpoint harus sama dengan path template FastAPI
PRIVILEGES = [
    ("List User", "users", "GET", "/api/v1/users"),
    ("Buat User", "users-create", "POST", "/api/v1/users"),
    ("Detail User", "users-detail", "GET", "/api/v1/users/{user_id}"),
    ("Ubah User", "users-update", "PUT", "/api/v1/users/{user_id}"),
    ("Hapus User", "users-delete", "DELETE", "/api/v1/users/{user_id}"),
    ("Assign Role", "users-assign-roles", "POST", "/api/v1/users/{user_id}/roles"),
    ("List Role", "roles", "GET", "/api/v1/roles"),
    ("Buat Role", "roles-create", "POST", "/api/v1/roles"),
    ("Ubah Pengaturan", "settings-update", "PUT", "/api/v1/settings"),
    ("List Antrian", "queues", "GET", "/api/v1/queues"),
    ("Panggil Antrian", "queues-call", "PUT", "/api/v1/queues/{queue_id}/call"),
    ("Konfirmasi Antrian", "queues-confirm", "PUT", "/api/v1/queues/{queue_id}/confirm"),
]

OPERATOR_ROUTES = {"queues", "queues-call", "queues-confirm"}


async def seed() -> None:
    async with async_session_maker() as session:
        # Cabang + konfigurasi antrian
        branch = (
            await session.execute(
                select(Branch).where(Branch.branch_code == BRANCH_CODE)
            )
        ).scalar_one_or_none()
        if branch is None:
            session.add(
                Branch(
                    branch_code=BRANCH_CODE,
                    branch_name="Kantor Pusat",
                    address="Jakarta",
                    is_active=True,
                )
            )
            session.add(
                QueueSettings(
                    branch_code=BRANCH_CODE,
                    show_title="Selamat Datang di Q-Master",
                    queue_prefix="A",
                    is_active=True,
                )
            )
            print(f"Cabang {BRANCH_CODE} + konfigurasi antrian dibuat")

        # Privileges
        privileges_by_route: dict[str, Privilege] = {}
        for name, route_name, method, endpoint in PRIVILEGES:
            privilege = (
                await session.execute(
                    select(Privilege).where(
                        Privilege.route_name == route_name,
                        Privilege.method == method,
                        Privilege.is_deleted.is_not(True),
                    )
                )
            ).scalar_one_or_none()
            if privilege is None:
                privilege = Privilege(
                    name=name,
                    route_name=route_name,
                    method=method,
                    endpoint=endpoint,
                    user_type=USER_TYPE,
                    order=len(privileges_by_route) + 1,
                )
                session.add(privilege)
                await session.flush()
            privileges_by_route[route_name] = privilege

        # Roles
        async def get_or_create_role(name: str, description: str) -> Role:
            role = (
                await session.execute(
                    select(Role).where(Role.name == name, Role.is_deleted.is_not(True))
                )
            ).scalar_one_or_none()
            if role is None:
                role = Role(
                    name=name,
                    description=description,
                    user_type=USER_TYPE,
                    is_active=True,
                    is_waiting_approval=False,
                )
                session.add(role)
                await session.flush()
                print(f"Role {name} dibuat")
            return role

        admin_role = await get_or_create_role("ADMIN", "Akses penuh backoffice")
        operator_role = await get_or_create_role("OPERATOR", "Operasional antrian")

        async def link_role_privileges(role: Role, route_names: set[str]) -> None:
            for route_name in route_names:
                privilege = privileges_by_route[route_name]
                exists = (
                    await session.execute(
                        select(RolePrivilege).where(
                            RolePrivilege.role_id == role.id,
                            RolePrivilege.privilege_id == privilege.id,
                        )
                    )
                ).scalar_one_or_none()
                if exists is None:
                    session.add(
                        RolePrivilege(role_id=role.id, privilege_id=privilege.id)
                    )

        await link_role_privileges(admin_role, set(privileges_by_route))
        await link_role_privileges(operator_role, OPERATOR_ROUTES)

        # Admin user
        admin = (
            await session.execute(
                select(UserPortal).where(
                    func.lower(UserPortal.username) == ADMIN_USERNAME,
                    UserPortal.is_deleted.is_not(True),
                )
            )
        ).scalar_one_or_none()
        if admin is None:
            password = os.environ.get("SEED_ADMIN_PASSWORD", "Admin#123")
            hashed = hash_password(password)
            admin = UserPortal(
                username=ADMIN_USERNAME,
                password=hashed,
                email="admin@qmaster.local",
                fullname="Administrator",
                branch_code=BRANCH_CODE,
                user_type=USER_TYPE,
                user_status="ACTIVE",
                is_active=True,
                is_waiting_approval=False,
                first_login=1,
                failed_login_attempt=0,
            )
            session.add(admin)
            await session.flush()
            session.add(
                PasswordHistory(user_id=admin.id, value=hashed, created_by="SYSTEM")
            )
            session.add(UserRole(user_id=admin.id, role_id=admin_role.id))
            print(f"User {ADMIN_USERNAME} dibuat (password: {password})")
        else:
            print(f"User {ADMIN_USERNAME} sudah ada — dilewati")

        await session.commit()
        print("Seed selesai")


if __name__ == "__main__":
    asyncio.run(seed())
