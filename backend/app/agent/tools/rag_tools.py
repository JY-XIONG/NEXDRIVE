import json

from langchain_core.tools import StructuredTool

from app.agent.middleware import monitored_tool
from app.rag.rag_service import RagService


def build_rag_tool() -> StructuredTool:
    @monitored_tool("rag_summarize")
    def rag_summarize(query: str) -> str:
        """检索车辆通用知识库并基于资料回答，不用于查询用户私有数据。"""
        return json.dumps(
            {"ok": True, "answer": RagService().summarize(query)},
            ensure_ascii=False,
        )

    return StructuredTool.from_function(
        rag_summarize,
        name="rag_summarize",
        description="检索车辆通用知识库。适用于故障灯、保养、安全和驾驶知识。",
    )
