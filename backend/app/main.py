import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    auth,
    chat,
    driving_records,
    maintenance,
    reports,
    system,
    users,
    vehicles,
    weather,
)
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.database.init_db import init_database

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_database()
    logger.info("驭程 NEXDRIVE 后端启动")
    yield
    logger.info("驭程 NEXDRIVE 后端停止")


app = FastAPI(
    title="驭程 NEXDRIVE API",
    description="基于 RAG 与 ReAct Agent 的智能用车与车辆养护平台",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "code": exc.code},
    )


@app.get("/health", tags=["系统"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "nexdrive"}


for route in [
    auth.router,
    users.router,
    vehicles.router,
    maintenance.router,
    driving_records.router,
    weather.router,
    reports.router,
    chat.router,
    system.router,
]:
    app.include_router(route, prefix=settings.api_prefix)
