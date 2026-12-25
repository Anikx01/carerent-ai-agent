from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import SessionDep
from app.modules.chat.router import chat_router
from app.modules.diagnostics.router import diagnostics_router
from app.modules.equipment.router import equipment_router
from app.modules.knowledge.router import knowledge_router
from app.modules.requests.router import requests_router
from app.modules.users.router import auth_router, users_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(equipment_router)
api_router.include_router(diagnostics_router)
api_router.include_router(requests_router)
api_router.include_router(knowledge_router)
api_router.include_router(chat_router)


@api_router.get("/health", tags=["health"])
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"status": "ok", "app": settings.APP_NAME}


@api_router.get("/health/db", tags=["health"])
async def health_db(session: SessionDep) -> dict[str, str]:
    version = (await session.execute(text("SELECT version();"))).scalar_one()
    ext = await session.execute(
        text("SELECT extname FROM pg_extension WHERE extname = 'vector';")
    )
    has_vector = ext.scalar_one_or_none() is not None
    return {
        "database": "connected",
        "version": version,
        "has_vector": "yes" if has_vector else "no",
    }
