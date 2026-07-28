import functools
import inspect
import json
import logging
import time
from collections.abc import Callable
from typing import Any

from app.agent.context import AgentRuntimeContext

logger = logging.getLogger(__name__)


def monitored_tool(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Log tool duration and convert exceptions to safe, model-readable results."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        if inspect.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                started = time.perf_counter()
                logger.info("Agent 工具开始 name=%s", name)
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    logger.exception("Agent 工具失败 name=%s", name)
                    return json.dumps(
                        {"ok": False, "error": str(exc)},
                        ensure_ascii=False,
                        default=str,
                    )
                finally:
                    logger.info(
                        "Agent 工具结束 name=%s duration_ms=%.2f",
                        name,
                        (time.perf_counter() - started) * 1000,
                    )

            return async_wrapper

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            started = time.perf_counter()
            logger.info("Agent 工具开始 name=%s", name)
            try:
                return func(*args, **kwargs)
            except Exception as exc:  # tool boundary deliberately converts all errors
                logger.exception("Agent 工具失败 name=%s", name)
                return json.dumps(
                    {"ok": False, "error": str(exc)}, ensure_ascii=False, default=str
                )
            finally:
                logger.info(
                    "Agent 工具结束 name=%s duration_ms=%.2f",
                    name,
                    (time.perf_counter() - started) * 1000,
                )

        return wrapper

    return decorator


def prompt_for_context(context: AgentRuntimeContext) -> str:
    prompt_name = "report_prompt.txt" if context.report else "main_prompt.txt"
    prompt_path = context.db.info.get("prompt_dir")
    if prompt_path:
        from pathlib import Path

        return (Path(prompt_path) / prompt_name).read_text(encoding="utf-8")
    from app.core.config import BACKEND_DIR

    return (BACKEND_DIR / "app" / "prompts" / prompt_name).read_text(encoding="utf-8")
