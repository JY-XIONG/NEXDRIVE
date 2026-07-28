from app.core.config import Settings, get_settings
from app.core.exceptions import ConfigurationError


def create_chat_model(settings: Settings | None = None):
    """Create the DashScope chat model only when an AI request needs it."""
    config = settings or get_settings()
    if not config.dashscope_api_key:
        raise ConfigurationError("缺少 DASHSCOPE_API_KEY，聊天模型不可用")
    from langchain_community.chat_models.tongyi import ChatTongyi

    return ChatTongyi(
        model=config.chat_model_name,
        dashscope_api_key=config.dashscope_api_key,
    )


def create_embedding_model(settings: Settings | None = None):
    """Create the DashScope embedding model lazily."""
    config = settings or get_settings()
    if not config.dashscope_api_key:
        raise ConfigurationError("缺少 DASHSCOPE_API_KEY，向量模型不可用")
    from langchain_community.embeddings import DashScopeEmbeddings

    return DashScopeEmbeddings(
        model=config.embedding_model_name,
        dashscope_api_key=config.dashscope_api_key,
    )
