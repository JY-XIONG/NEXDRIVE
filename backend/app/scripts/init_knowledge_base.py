from app.rag.vector_store import initialize_knowledge_base


def main() -> None:
    try:
        result = initialize_knowledge_base()
    except Exception as exc:
        message = str(exc).strip().replace("\n", " ")
        print(f"知识库初始化失败：{message or '外部向量服务暂时不可用'}")
        raise SystemExit(1) from None
    print(
        f"知识库初始化完成：新增文件 {result['added_files']}，"
        f"新增分片 {result['added_chunks']}。"
    )


if __name__ == "__main__":
    main()
