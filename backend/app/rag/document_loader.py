import hashlib
from pathlib import Path

from langchain_core.documents import Document


def file_md5(path: Path) -> str:
    digest = hashlib.md5()  # noqa: S324 - content identity, not cryptographic security
    with path.open("rb") as handle:
        while chunk := handle.read(64 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def load_document(path: Path) -> list[Document]:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        text = path.read_text(encoding="utf-8")
        return [Document(page_content=text, metadata={"source": path.name})] if text.strip() else []
    if suffix == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader

        return PyPDFLoader(str(path)).load()
    return []


def list_knowledge_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in {".txt", ".pdf"}
    )
