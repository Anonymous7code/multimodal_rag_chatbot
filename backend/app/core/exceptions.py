"""
Custom exceptions for the multimodal RAG application
"""
from typing import Optional, Any, Dict


class RAGException(Exception):
    """Base exception for RAG-related errors"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DocumentProcessingError(RAGException):
    """Raised when document processing fails"""
    pass


class EmbeddingError(RAGException):
    """Raised when embedding generation fails"""
    pass


class ModelError(RAGException):
    """Raised when model inference fails"""
    pass


class VectorStoreError(RAGException):
    """Raised when vector store operations fail"""
    pass


class ConfigurationError(RAGException):
    """Raised when configuration is invalid"""
    pass


class AuthenticationError(RAGException):
    """Raised when authentication fails"""
    pass


class RateLimitError(RAGException):
    """Raised when rate limits are exceeded"""
    pass


class ValidationError(RAGException):
    """Raised when input validation fails"""
    pass


class FileFormatError(DocumentProcessingError):
    """Raised when unsupported file format is encountered"""
    pass


class FileSizeError(DocumentProcessingError):
    """Raised when file size exceeds limits"""
    pass


class TemplateError(RAGException):
    """Raised when template processing fails"""
    pass
