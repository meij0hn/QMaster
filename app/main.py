from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.bootstrap import init_database
from app.domains.auth.router import router as auth_router
from app.domains.backoffice.router import (
    privileges_router,
    roles_router,
    users_router,
)
from app.domains.queues.router import router as queues_router
from app.domains.settings.router import router as settings_router

@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_database()
    yield


app = FastAPI(title="Q-Master API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(auth_router)
api_v1.include_router(users_router)
api_v1.include_router(roles_router)
api_v1.include_router(privileges_router)
api_v1.include_router(settings_router)
api_v1.include_router(queues_router)
app.include_router(api_v1)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
