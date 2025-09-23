"""
Core configuration management using Pydantic Settings
"""
import os
from typing import List, Optional, Union
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseModel):
    """Database configuration settings"""
    chroma_db_path: str = Field(default="./data/chroma_db")
    collection_name: str = Field(default="multimodal_rag")
    similarity_top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class ModelConfig(BaseModel):
    """Model configuration settings"""
    provider: str = Field(default="gemini", regex="^(gemini|ollama)$")
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.1:latest")
    default_embedding_model: str = Field(default="all-MiniLM-L6-v2")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4000, ge=100, le=8000)


class DocumentConfig(BaseModel):
    """Document processing configuration"""
    max_file_size_mb: int = Field(default=50, ge=1, le=500)
    supported_formats: List[str] = Field(
        default=["pdf", "docx", "txt", "xlsx", "csv", "jpg", "jpeg", "png", "gif", "bmp"]
    )
    chunk_size: int = Field(default=1000, ge=100, le=4000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)


class SecurityConfig(BaseModel):
    """Security configuration"""
    secret_key: str = Field(default="your_secret_key_change_in_production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30, ge=5, le=1440)


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = Field(default="INFO", regex="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    format: str = Field(default="json", regex="^(json|text)$")


class PerformanceConfig(BaseModel):
    """Performance and resource configuration"""
    max_concurrent_requests: int = Field(default=10, ge=1, le=100)
    request_timeout: int = Field(default=300, ge=30, le=1800)
    redis_url: str = Field(default="redis://localhost:6379/0")
    cache_ttl: int = Field(default=3600, ge=300, le=86400)


class UIConfig(BaseModel):
    """UI configuration settings"""
    default_template: str = Field(default="default")
    enable_chat_history: bool = Field(default=True)
    max_chat_history: int = Field(default=100, ge=10, le=1000)
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8501"]
    )


class Settings(BaseSettings):
    """Main settings class that aggregates all configuration"""
    
    # Sub-configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    models: ModelConfig = Field(default_factory=ModelConfig)
    documents: DocumentConfig = Field(default_factory=DocumentConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    
    # Environment settings
    environment: str = Field(default="development", regex="^(development|production|testing)$")
    debug: bool = Field(default=True)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_nested_delimiter="__"
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Override with environment variables if they exist
        if os.getenv("GEMINI_API_KEY"):
            self.models.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if os.getenv("OPENAI_API_KEY"):
            self.models.openai_api_key = os.getenv("OPENAI_API_KEY")
        if os.getenv("OLLAMA_BASE_URL"):
            self.models.ollama_base_url = os.getenv("OLLAMA_BASE_URL")
        if os.getenv("MODEL_PROVIDER"):
            self.models.provider = os.getenv("MODEL_PROVIDER")
    
    @property
    def is_development(self) -> bool:
        return self.environment == "development"
    
    @property
    def is_production(self) -> bool:
        return self.environment == "production"


# Global settings instance
settings = Settings()
