import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from langchain_core.documents import Document

from app.core.config import Settings, get_settings
from app.core.model_factory import create_embedding_model
from app.rag.document_loader import file_md5, list_knowledge_files, load_document
from app.rag.text_splitter import split_documents

logger = logging.getLogger(__name__)


class DocumentSink(Protocol):
    def add_documents(self, documents: list[Document], ids: list[str] | None = None) -> object: ...


def create_embeddings(settings: Settings | None = None):
    return create_embedding_model(settings)


def create_vector_store(settings: Settings | None = None):
    config = settings or get_settings()
    from chromadb.config import Settings as ChromaSettings
    from langchain_chroma import Chroma

    # Chroma 0.6.x may log a harmless posthog signature mismatch even when
    # anonymized telemetry is disabled; keep CLI/API output focused on RAG errors.
    logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)
    return Chroma(
        collection_name="nexdrive_vehicle_knowledge",
        embedding_function=create_embeddings(config),
        persist_directory=str(config.data_dir / "chroma_db"),
        client_settings=ChromaSettings(anonymized_telemetry=False),
    )


class KnowledgeBaseInitializer:
    """Repeatable knowledge ingestion with file-content hash deduplication."""

    def __init__(
        self,
        sink: DocumentSink,
        knowledge_dir: Path,
        hash_store: Path,
        settings: Settings | None = None,
    ):
        self.sink = sink
        self.knowledge_dir = knowledge_dir
        self.hash_store = hash_store
        self.settings = settings or get_settings()

    def _read_state(self) -> dict[str, object]:
        if not self.hash_store.exists():
            return {"files": {}}
        try:
            raw = json.loads(self.hash_store.read_text(encoding="utf-8"))
            if "files" in raw:
                return raw
            # 兼容早期仅保存 {文件名: MD5} 的索引。
            return {
                "files": {
                    name: {"hash": digest, "ids": []}
                    for name, digest in raw.items()
                    if isinstance(digest, str)
                }
            }
        except (json.JSONDecodeError, OSError):
            logger.warning("知识库哈希索引损坏，将重新建立")
            return {"files": {}}

    def run(self) -> dict[str, int]:
        state = self._read_state()
        files_state = state.get("files", {})
        if not isinstance(files_state, dict):
            files_state = {}
        added_files = 0
        added_chunks = 0
        knowledge_files = list_knowledge_files(self.knowledge_dir)
        active_names = {path.name for path in knowledge_files}
        for removed_name in set(files_state) - active_names:
            old = files_state.pop(removed_name, {})
            self._delete_ids(old.get("ids", []) if isinstance(old, dict) else [])
            logger.info("已移除知识文件向量: %s", removed_name)
        for path in knowledge_files:
            digest = file_md5(path)
            old = files_state.get(path.name, {})
            old_hash = old.get("hash") if isinstance(old, dict) else old
            if old_hash == digest:
                logger.info("知识文件未变化，跳过: %s", path.name)
                continue
            chunks = split_documents(load_document(path), self.settings)
            if not chunks:
                continue
            if isinstance(old, dict):
                self._delete_ids(old.get("ids", []))
            ids = [f"{digest}:{index}" for index in range(len(chunks))]
            self.sink.add_documents(chunks, ids=ids)
            files_state[path.name] = {"hash": digest, "ids": ids}
            added_files += 1
            added_chunks += len(chunks)
            logger.info("知识文件写入完成: %s, chunks=%s", path.name, len(chunks))
        vector_count = sum(
            len(item.get("ids", []))
            for item in files_state.values()
            if isinstance(item, dict)
        )
        state = {
            "files": files_state,
            "document_count": len(files_state),
            "vector_count": vector_count,
            "last_initialized_at": datetime.now(UTC).isoformat(),
            "embedding_model": self.settings.embedding_model_name,
        }
        self.hash_store.parent.mkdir(parents=True, exist_ok=True)
        self.hash_store.write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {"added_files": added_files, "added_chunks": added_chunks}

    def _delete_ids(self, ids: object) -> None:
        if not isinstance(ids, list) or not ids:
            return
        delete = getattr(self.sink, "delete", None)
        if callable(delete):
            delete(ids=ids)


def initialize_knowledge_base(settings: Settings | None = None) -> dict[str, int]:
    config = settings or get_settings()
    return KnowledgeBaseInitializer(
        create_vector_store(config),
        config.data_dir / "knowledge",
        config.data_dir / "document_hashes.json",
        config,
    ).run()


def knowledge_base_status(settings: Settings | None = None) -> dict[str, object]:
    config = settings or get_settings()
    state_file = config.data_dir / "document_hashes.json"
    state: dict[str, object] = {}
    if state_file.exists():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logger.warning("读取知识库状态失败")
    files = state.get("files", {})
    if not isinstance(files, dict):
        files = state if all(isinstance(value, str) for value in state.values()) else {}
    vector_count = state.get("vector_count", 0)
    if not isinstance(vector_count, int):
        vector_count = 0
    return {
        "initialized": bool(files) and vector_count > 0,
        "document_count": len(files),
        "vector_count": vector_count,
        "last_initialized_at": state.get("last_initialized_at"),
        "embedding_model": config.embedding_model_name,
        "configuration_complete": bool(config.dashscope_api_key),
    }
