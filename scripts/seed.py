"""CLI untuk menjalankan seed manual:
    .venv/bin/python -m scripts.seed
"""
import asyncio

from app.core.seed import seed

if __name__ == "__main__":
    asyncio.run(seed())
