import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

from app.core.database import get_session
from app.core.security import hash_password
from app.domains.backoffice.models import (
    Privilege,
    Role,
    RolePrivilege,
    UserPortal,
    UserRole,
)
from app.domains.settings.models import Branch, QueueSettings
from app.main import app

ADMIN_PASSWORD = "Admin#123"

SEED_PRIVILEGES = [
    ("GET", "/api/v1/users"),
    ("POST", "/api/v1/users"),
    ("GET", "/api/v1/queues"),
    ("PUT", "/api/v1/queues/{queue_id}/call"),
    ("PUT", "/api/v1/queues/{queue_id}/confirm"),
    ("PUT", "/api/v1/settings"),
]


@pytest_asyncio.fixture
async def session_maker():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


@pytest_asyncio.fixture
async def seed_data(session_maker):
    async with session_maker() as session:
        session.add(
            Branch(branch_code="HO001", branch_name="Kantor Pusat", is_active=True)
        )
        session.add(
            QueueSettings(
                branch_code="HO001",
                show_title="Selamat Datang",
                queue_prefix="A",
                is_active=True,
            )
        )

        admin_role = Role(name="ADMIN", user_type="BACKOFFICE", is_active=True)
        session.add(admin_role)
        await session.flush()

        for order, (method, endpoint) in enumerate(SEED_PRIVILEGES, start=1):
            privilege = Privilege(
                name=f"{method} {endpoint}",
                method=method,
                endpoint=endpoint,
                user_type="BACKOFFICE",
                order=order,
            )
            session.add(privilege)
            await session.flush()
            session.add(
                RolePrivilege(role_id=admin_role.id, privilege_id=privilege.id)
            )

        admin = UserPortal(
            username="admin",
            password=hash_password(ADMIN_PASSWORD),
            email="admin@test.local",
            branch_code="HO001",
            user_type="BACKOFFICE",
            user_status="ACTIVE",
            is_active=True,
            failed_login_attempt=0,
        )
        session.add(admin)
        await session.flush()
        session.add(UserRole(user_id=admin.id, role_id=admin_role.id))

        # User tanpa role/privilege — untuk menguji 403
        session.add(
            UserPortal(
                username="noprava",
                password=hash_password(ADMIN_PASSWORD),
                user_type="BACKOFFICE",
                is_active=True,
                failed_login_attempt=0,
            )
        )

        await session.commit()


@pytest_asyncio.fixture
async def client(session_maker, seed_data):
    async def override_get_session():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client
    app.dependency_overrides.clear()


async def login(client: AsyncClient, username: str = "admin") -> dict:
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()


def auth_header(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}
