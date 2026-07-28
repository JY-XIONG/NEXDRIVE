import logging
from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import SystemMessage
from langgraph.prebuilt import create_react_agent

from app.agent.context import AgentRuntimeContext
from app.agent.middleware import prompt_for_context
from app.agent.tools.rag_tools import build_rag_tool
from app.agent.tools.report_tools import build_report_tools
from app.agent.tools.vehicle_tools import build_vehicle_tools
from app.agent.tools.weather_tools import build_weather_tools
from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError
from app.core.model_factory import create_chat_model

logger = logging.getLogger(__name__)


class ReactAgent:
    """Request-scoped ReAct agent with trusted runtime context."""

    def __init__(
        self, context: AgentRuntimeContext, settings: Settings | None = None
    ):
        self.context = context
        self.settings = settings or get_settings()

    def _graph(self):
        if not self.settings.dashscope_api_key:
            raise ConfigurationError("缺少 DASHSCOPE_API_KEY，智能助手暂不可用")
        model = create_chat_model(self.settings)
        tools = [
            build_rag_tool(),
            *build_weather_tools(self.context),
            *build_vehicle_tools(self.context),
            *build_report_tools(self.context),
        ]

        def dynamic_prompt(state: dict[str, Any]) -> list[Any]:
            logger.info(
                "Agent 模型调用 messages=%s report=%s",
                len(state["messages"]),
                self.context.report,
            )
            return [
                SystemMessage(content=prompt_for_context(self.context)),
                *state["messages"],
            ]

        return create_react_agent(model, tools, prompt=dynamic_prompt)

    async def stream_events(self, message: str) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        graph = self._graph()
        async for update in graph.astream(
            {"messages": [("user", message)]},
            stream_mode="updates",
        ):
            for node, state in update.items():
                for item in state.get("messages", []):
                    message_type = getattr(item, "type", "")
                    if message_type == "tool":
                        yield "tool", {
                            "name": getattr(item, "name", node),
                            "content": str(item.content),
                        }
                    elif message_type == "ai" and item.content:
                        yield "message", {"content": str(item.content)}
