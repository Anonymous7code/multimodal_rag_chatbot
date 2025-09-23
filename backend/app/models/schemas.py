"""
Pydantic models for API request/response schemas
"""
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict, validator
from .enums import (
    ModelProvider, DocumentType, ChatRole, TemplateType, 
    ProcessingStatus, EmbeddingModel, ResponseFormat
)


class BaseSchema(BaseModel):
    """Base schema with common configuration"""
    model_config = ConfigDict(
        use_enum_values=True,
        validate_assignment=True,
        arbitrary_types_allowed=True
    )


class HealthResponse(BaseSchema):
    """Health check response"""
    status: str = "healthy"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0.0"
    services: Dict[str, bool] = Field(default_factory=dict)


class ChatMessage(BaseSchema):
    """Individual chat message"""
    role: ChatRole
    content: str
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseSchema):
    """Chat request from user"""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[str] = None
    model_provider: Optional[ModelProvider] = None
    template_type: Optional[TemplateType] = TemplateType.DEFAULT
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=4000, ge=100, le=8000)
    include_context: bool = True
    context_limit: int = Field(default=5, ge=1, le=20)
    response_format: ResponseFormat = ResponseFormat.TEXT
    stream: bool = False


class ChatResponse(BaseSchema):
    """Chat response to user"""
    response: str
    conversation_id: str
    model_used: str
    template_used: str
    processing_time: float
    tokens_used: Optional[int] = None
    context_documents: List[str] = Field(default_factory=list)
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


class DocumentUploadRequest(BaseSchema):
    """Document upload request"""
    filename: str
    content_type: str
    size: int
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    process_immediately: bool = True
    
    @validator('size')
    def validate_file_size(cls, v):
        max_size = 50 * 1024 * 1024  # 50MB in bytes
        if v > max_size:
            raise ValueError(f'File size {v} exceeds maximum allowed size of {max_size} bytes')
        return v


class DocumentUploadResponse(BaseSchema):
    """Document upload response"""
    document_id: str
    filename: str
    status: ProcessingStatus
    message: str
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow)


class DocumentInfo(BaseSchema):
    """Document information"""
    id: str
    filename: str
    document_type: DocumentType
    size: int
    upload_timestamp: datetime
    processing_status: ProcessingStatus
    chunk_count: int = 0
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


class DocumentListResponse(BaseSchema):
    """List of documents response"""
    documents: List[DocumentInfo]
    total_count: int
    page: int = 1
    page_size: int = 10


class EmbeddingRequest(BaseSchema):
    """Embedding generation request"""
    text: str = Field(..., min_length=1, max_length=50000)
    model: EmbeddingModel = EmbeddingModel.MINILM_L6_V2
    normalize: bool = True


class EmbeddingResponse(BaseSchema):
    """Embedding generation response"""
    embedding: List[float]
    model_used: str
    input_length: int
    processing_time: float


class SearchRequest(BaseSchema):
    """Vector search request"""
    query: str = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    filter_metadata: Optional[Dict[str, Any]] = None


class SearchResult(BaseSchema):
    """Individual search result"""
    content: str
    metadata: Dict[str, Any]
    similarity_score: float
    document_id: str
    chunk_id: str


class SearchResponse(BaseSchema):
    """Vector search response"""
    results: List[SearchResult]
    query: str
    total_results: int
    processing_time: float


class TemplateRequest(BaseSchema):
    """Template customization request"""
    template_type: TemplateType
    system_prompt: str = Field(..., min_length=10, max_length=5000)
    user_prompt_template: str = Field(..., min_length=10, max_length=5000)
    parameters: Optional[Dict[str, Any]] = None


class TemplateResponse(BaseSchema):
    """Template response"""
    template_type: TemplateType
    system_prompt: str
    user_prompt_template: str
    parameters: Dict[str, Any]
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ModelInfoRequest(BaseSchema):
    """Model information request"""
    provider: ModelProvider


class ModelInfo(BaseSchema):
    """Model information"""
    name: str
    provider: ModelProvider
    description: str
    context_length: int
    supports_streaming: bool
    supports_multimodal: bool
    available: bool


class ModelListResponse(BaseSchema):
    """Available models response"""
    models: List[ModelInfo]
    default_model: str


class ConfigRequest(BaseSchema):
    """Configuration update request"""
    section: str
    settings: Dict[str, Any]


class ConfigResponse(BaseSchema):
    """Configuration response"""
    section: str
    settings: Dict[str, Any]
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseSchema):
    """Error response"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = None


class SuccessResponse(BaseSchema):
    """Generic success response"""
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Streaming response models
class StreamingChatChunk(BaseSchema):
    """Individual chunk in streaming chat response"""
    content: str
    is_final: bool = False
    metadata: Optional[Dict[str, Any]] = None


class ConversationHistory(BaseSchema):
    """Conversation history"""
    conversation_id: str
    messages: List[ChatMessage]
    created_at: datetime
    updated_at: datetime
    metadata: Optional[Dict[str, Any]] = None


class ConversationListResponse(BaseSchema):
    """List of conversations"""
    conversations: List[ConversationHistory]
    total_count: int
    page: int = 1
    page_size: int = 10
