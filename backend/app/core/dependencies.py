"""
FastAPI dependencies for dependency injection
"""
from functools import lru_cache
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import Settings
from ..services.rag_service import RAGService
from ..services.embedding_service import EmbeddingService
from ..services.model_service import ModelService
from ..services.template_service import TemplateService
from ..services.document_processor import DocumentProcessor
from ..utils.logger import get_logger, setup_logging, RequestLogger, generate_request_id, set_request_id

logger = get_logger(__name__)

# Global instances
_rag_service: Optional[RAGService] = None
_embedding_service: Optional[EmbeddingService] = None
_model_service: Optional[ModelService] = None
_template_service: Optional[TemplateService] = None
_document_processor: Optional[DocumentProcessor] = None

# Security
security = HTTPBearer(auto_error=False)


@lru_cache()
def get_settings() -> Settings:
    """Get application settings (cached)"""
    return Settings()


def setup_logging_dependency():
    """Setup logging based on settings"""
    settings = get_settings()
    return setup_logging(
        log_level=settings.logging.level,
        log_format=settings.logging.format
    )


async def get_embedding_service() -> EmbeddingService:
    """Get embedding service instance"""
    global _embedding_service
    
    if _embedding_service is None:
        settings = get_settings()
        _embedding_service = EmbeddingService(
            openai_api_key=settings.models.openai_api_key,
            cache_size=10000,
            max_batch_size=32
        )
    
    return _embedding_service


async def get_model_service() -> ModelService:
    """Get model service instance"""
    global _model_service
    
    if _model_service is None:
        settings = get_settings()
        _model_service = ModelService(
            gemini_api_key=settings.models.gemini_api_key,
            ollama_base_url=settings.models.ollama_base_url,
            openai_api_key=settings.models.openai_api_key,
            default_provider=settings.models.provider,
            request_timeout=settings.performance.request_timeout
        )
    
    return _model_service


async def get_template_service() -> TemplateService:
    """Get template service instance"""
    global _template_service
    
    if _template_service is None:
        from pathlib import Path
        templates_dir = Path("config/templates")
        _template_service = TemplateService(templates_dir)
    
    return _template_service


async def get_document_processor() -> DocumentProcessor:
    """Get document processor instance"""
    global _document_processor
    
    if _document_processor is None:
        settings = get_settings()
        _document_processor = DocumentProcessor(
            chunk_size=settings.documents.chunk_size,
            chunk_overlap=settings.documents.chunk_overlap
        )
    
    return _document_processor


async def get_rag_service(
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    model_service: ModelService = Depends(get_model_service),
    template_service: TemplateService = Depends(get_template_service),
    document_processor: DocumentProcessor = Depends(get_document_processor)
) -> RAGService:
    """Get RAG service instance"""
    global _rag_service
    
    if _rag_service is None:
        settings = get_settings()
        _rag_service = RAGService(
            chroma_db_path=settings.database.chroma_db_path,
            collection_name=settings.database.collection_name,
            embedding_service=embedding_service,
            model_service=model_service,
            template_service=template_service,
            document_processor=document_processor,
            embedding_model=settings.models.default_embedding_model,
            similarity_threshold=settings.database.similarity_threshold,
            top_k_results=settings.database.similarity_top_k
        )
    
    return _rag_service


def get_request_logger() -> RequestLogger:
    """Get request logger with correlation ID"""
    base_logger = get_logger("request")
    return RequestLogger(base_logger)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """
    Get current user from JWT token (placeholder implementation)
    In a real application, you would validate the JWT token here
    """
    if not credentials:
        return None
    
    # Placeholder - in production, validate JWT token
    return "anonymous_user"


def verify_api_key(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> bool:
    """Verify API key for protected endpoints"""
    settings = get_settings()
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # In production, validate against real API keys
    if credentials.credentials != settings.security.secret_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return True


async def setup_request_context():
    """Setup request context with correlation ID"""
    request_id = generate_request_id()
    set_request_id(request_id)
    return request_id
