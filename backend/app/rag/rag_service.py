import logging
import time

from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError
from app.core.model_factory import create_chat_model
from app.rag.vector_store import create_vector_store

logger = logging.getLogger(__name__)


class RagService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def summarize(self, query: str) -> str:
        if not self.settings.dashscope_api_key:
            raise ConfigurationError("缺少 DASHSCOPE_API_KEY，RAG 问答不可用")
        started = time.perf_counter()
        vector_store = create_vector_store(self.settings)
        documents = vector_store.similarity_search(query, k=self.settings.rag_top_k)
        logger.info(
            "RAG 检索完成 documents=%s duration_ms=%.2f",
            len(documents),
            (time.perf_counter() - started) * 1000,
        )
        if not documents:
            return "知识库中没有检索到足够资料，无法给出可靠回答。"
        sources = sorted(
            {
                str(document.metadata.get("source", "未知来源"))
                for document in documents
            }
        )
        context = "\n\n".join(
            f"[资料 {index}｜{document.metadata.get('source', '未知来源')}] "
            f"{document.page_content}"
            for index, document in enumerate(documents, 1)
        )
        prompt = (self.settings.data_dir.parent / "app" / "prompts" / "rag_prompt.txt").read_text(
            encoding="utf-8"
        )
        model = create_chat_model(self.settings)
        result = model.invoke(
            [
                ("system", prompt),
                ("human", f"问题：{query}\n\n检索资料：\n{context}"),
            ]
        )
        return f"{result.content}\n\n资料来源：{'、'.join(sources)}"
