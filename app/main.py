from fastapi import FastAPI
from pathlib import Path
from fastapi.responses import FileResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions.handlers import register_exception_handlers

settings = get_settings()

app = FastAPI(title=settings.APP_NAME, version="0.1.0")
STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/", include_in_schema=False)
async def serve_frontend() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


register_exception_handlers(app)
app.include_router(api_router)
