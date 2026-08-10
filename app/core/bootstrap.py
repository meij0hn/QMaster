"""Inisialisasi database saat startup aplikasi: alembic upgrade + seed data awal.

Aman untuk multi-worker (gunicorn -w N): pg_advisory_lock memastikan hanya satu
worker yang menjalankan migration/seed; worker lain menunggu lalu melewatinya
karena kedua proses idempotent.
"""
import asyncio
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.seed import seed

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Kunci arbitrer khusus bootstrap Q-Master; sama di semua worker
ADVISORY_LOCK_KEY = 981_521


def _run_alembic_upgrade() -> None:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    command.upgrade(config, "head")


async def init_database() -> None:
    if not (settings.auto_migrate or settings.auto_seed):
        return

    async with engine.connect() as conn:
        await conn.execute(
            text("SELECT pg_advisory_lock(:key)"), {"key": ADVISORY_LOCK_KEY}
        )
        try:
            if settings.auto_migrate:
                print("Bootstrap: alembic upgrade head", flush=True)
                # env.py alembic memakai asyncio.run() — harus di thread terpisah
                # karena di sini event loop sudah berjalan
                await asyncio.to_thread(_run_alembic_upgrade)
            if settings.auto_seed:
                print("Bootstrap: seed data awal", flush=True)
                await seed()
        finally:
            await conn.execute(
                text("SELECT pg_advisory_unlock(:key)"), {"key": ADVISORY_LOCK_KEY}
            )
