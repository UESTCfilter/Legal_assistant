"""
配置管理模块
支持配置文件和环境变量覆盖
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用信息
    APP_NAME: str = "法律AI助手"
    APP_VERSION: str = "0.5.0"
    APP_DESCRIPTION: str = "提供基础法律咨询问答服务和 RAG 知识库功能，支持多轮对话、用户认证"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    DEBUG: bool = False
    
    # API配置
    API_PREFIX: str = ""
    DOCS_URL: str = "/docs"
    REDOC_URL: str = "/redoc"
    
    # 大模型配置 (Kimi Coding Plan)
    MOONSHOT_API_KEY: Optional[str] = None
    MOONSHOT_BASE_URL: str = "https://api.moonshot.cn/v1"
    MOONSHOT_MODEL: str = "moonshot-v1-8k"
    
    # Anthropic 格式配置 (用于 Kimi Coding Plan)
    USE_ANTHROPIC_FORMAT: bool = True
    ANTHROPIC_BASE_URL: str = "https://api.kimi.com/coding"
    ANTHROPIC_MODEL: str = "kimi-for-coding"
    MOONSHOT_TEMPERATURE: float = 0.3
    MOONSHOT_MAX_TOKENS: int = 2000
    
    # RAG配置
    RAG_CHUNK_SIZE: int = 800
    RAG_CHUNK_OVERLAP: int = 100
    RAG_EMBEDDING_DIM: int = 384
    RAG_TOP_K: int = 5
    RAG_SEMANTIC_WEIGHT: float = 0.7
    RAG_BM25_WEIGHT: float = 0.3
    RAG_RELEVANCE_THRESHOLD_HIGH: float = 0.8
    RAG_RELEVANCE_THRESHOLD_MEDIUM: float = 0.5
    RAG_FALLBACK_THRESHOLD: float = 0.5  # RAG回退到基础模式的阈值
    
    # 数据库配置
    DATABASE_DIR: str = "data/db"
    DATABASE_NAME: str = "legal_ai.db"
    
    # 认证配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    """⚠️ 警告：生产环境必须修改此密钥！使用: openssl rand -hex 32"""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_DAYS: int = 7
    
    # 限流配置
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100  # 每分钟最大请求数
    RATE_LIMIT_WINDOW: int = 60  # 时间窗口（秒）
    
    # 对话配置
    CONVERSATION_MAX_CONVERSATIONS: int = 100
    CONVERSATION_EXPIRE_HOURS: int = 24
    CONVERSATION_MAX_TURNS: int = 10
    CONVERSATION_MAX_HISTORY_MESSAGES: int = 10
    
    # 文件上传配置
    UPLOAD_MAX_SIZE: int = 10 * 1024 * 1024  # 10MB
    UPLOAD_ALLOWED_EXTENSIONS: List[str] = [
        ".txt", ".md", ".pdf", ".docx", ".doc",
        ".png", ".jpg", ".jpeg", ".bmp", ".tiff",
        ".xlsx", ".xls", ".csv",
        ".html", ".htm",
        ".json", ".xml"
    ]
    
    # 知识库文档路径
    DOCUMENTS_PATH: str = "data/legal_docs"
    RAG_DATA_PATH: str = "rag_data"
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE: Optional[str] = "logs/legal_ai.log"
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # 网络搜索配置
    SEARCH_ENABLED: bool = True
    SEARCH_DEFAULT_LIMIT: int = 5
    SEARCH_MAX_LIMIT: int = 20
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置实例（缓存）"""
    return Settings()


# 全局配置实例
settings = get_settings()


# 便捷访问函数
def get_database_url() -> str:
    """获取数据库URL"""
    db_path = os.path.join(
        os.path.dirname(__file__),
        "..",  # 回到backend目录
        settings.DATABASE_DIR,
        settings.DATABASE_NAME
    )
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return f"sqlite+aiosqlite:///{db_path}"


def get_sync_database_url() -> str:
    """获取同步数据库URL"""
    db_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        settings.DATABASE_DIR,
        settings.DATABASE_NAME
    )
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return f"sqlite:///{db_path}"


def get_documents_path() -> str:
    """获取文档路径"""
    path = os.path.join(
        os.path.dirname(__file__),
        "..",
        settings.DOCUMENTS_PATH
    )
    os.makedirs(path, exist_ok=True)
    return path


def get_rag_data_path() -> str:
    """获取RAG数据路径"""
    path = os.path.join(
        os.path.dirname(__file__),
        settings.RAG_DATA_PATH
    )
    os.makedirs(path, exist_ok=True)
    return path


def get_log_file_path() -> Optional[str]:
    """获取日志文件路径"""
    if settings.LOG_FILE:
        log_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            settings.LOG_FILE
        )
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        return log_path
    return None
