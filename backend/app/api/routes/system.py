from fastapi import APIRouter
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, DbSession
from app.core.config import get_settings
from app.rag.vector_store import knowledge_base_status

router = APIRouter(prefix="/system", tags=["系统状态"])

EXPECTED_TABLES = {
    "users",
    "vehicles",
    "maintenance_records",
    "driving_records",
}


def _database_status(db: Session) -> tuple[bool, bool]:
    try:
        db.execute(text("SELECT 1"))
        tables = set(inspect(db.get_bind()).get_table_names())
        return True, EXPECTED_TABLES.issubset(tables)
    except Exception:
        return False, False


@router.get("/rag-status")
def rag_status(_: CurrentUser) -> dict[str, object]:
    return knowledge_base_status()


@router.get("/status")
def system_status(db: DbSession, _: CurrentUser) -> dict[str, object]:
    settings = get_settings()
    database_connected, tables_initialized = _database_status(db)
    return {
        "fastapi_connected": True,
        "database_connected": database_connected,
        "database_tables_initialized": tables_initialized,
        "dashscope_configured": bool(settings.dashscope_api_key),
        "amap_configured": bool(settings.amap_web_key),
        "qweather_configured": bool(
            settings.qweather_api_host and settings.qweather_api_key
        ),
        "rag": knowledge_base_status(settings),
        "chat_model": settings.chat_model_name,
        "embedding_model": settings.embedding_model_name,
    }
