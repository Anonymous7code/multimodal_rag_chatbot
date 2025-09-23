"""
Main FastAPI application
"""
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import time
from contextlib import asynccontextmanager

from .api.v1 import router as api_v1_router
from .core.config import Settings
from .core.exceptions import RAGException, ModelError, DocumentProcessingError, VectorStoreError
from .utils.logger import setup_logging, get_logger


# Initialize settings
settings = Settings()

# Setup logging
logger = setup_logging(
    log_level=settings.logging.level,
    log_format=settings.logging.format
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting up multimodal RAG chatbot application")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")


# Create FastAPI app
app = FastAPI(
    title="Multimodal RAG Chatbot API",
    description="""
    A production-grade multimodal RAG (Retrieval-Augmented Generation) chatbot API.
    
    ## Features
    
    * **Multimodal Document Processing**: Support for PDF, DOCX, TXT, XLSX, CSV, and image files
    * **Multiple Embedding Models**: Choose from various embedding models including SentenceTransformers and OpenAI
    * **Multiple LLM Providers**: Support for Google Gemini, Ollama, and OpenAI models
    * **Template System**: Customizable prompt templates for different use cases
    * **Vector Storage**: Efficient similarity search with ChromaDB
    * **Streaming Responses**: Real-time streaming chat responses
    * **Production Ready**: Comprehensive logging, error handling, and monitoring
    
    ## Usage
    
    1. Upload documents using `/api/v1/documents/upload`
    2. Chat with your documents using `/api/v1/chat/`
    3. Search documents directly using `/api/v1/documents/search`
    4. Manage templates and models through respective endpoints
    """,
    version="1.0.0",
    contact={
        "name": "Multimodal RAG API",
        "url": "https://github.com/your-repo/multimodal-rag-chatbot",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    lifespan=lifespan,
    debug=settings.debug
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ui.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware for production
if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header to responses"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Global exception handlers
@app.exception_handler(RAGException)
async def rag_exception_handler(request: Request, exc: RAGException):
    """Handle RAG-specific exceptions"""
    logger.error(
        "RAG exception occurred",
        error=str(exc),
        details=exc.details,
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "RAG Processing Error",
            "message": exc.message,
            "details": exc.details,
            "timestamp": time.time()
        }
    )


@app.exception_handler(ModelError)
async def model_error_handler(request: Request, exc: ModelError):
    """Handle model service errors"""
    logger.error(
        "Model error occurred",
        error=str(exc),
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={
            "error": "Model Service Error", 
            "message": exc.message,
            "timestamp": time.time()
        }
    )


@app.exception_handler(DocumentProcessingError)
async def document_processing_error_handler(request: Request, exc: DocumentProcessingError):
    """Handle document processing errors"""
    logger.error(
        "Document processing error occurred",
        error=str(exc),
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Document Processing Error",
            "message": exc.message,
            "details": exc.details,
            "timestamp": time.time()
        }
    )


@app.exception_handler(VectorStoreError)
async def vector_store_error_handler(request: Request, exc: VectorStoreError):
    """Handle vector store errors"""
    logger.error(
        "Vector store error occurred",
        error=str(exc),
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Vector Store Error",
            "message": exc.message,
            "timestamp": time.time()
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors"""
    logger.error(
        "Validation error occurred",
        error=str(exc),
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Validation Error",
            "message": str(exc),
            "timestamp": time.time()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other exceptions"""
    logger.error(
        "Unexpected error occurred",
        error=str(exc),
        error_type=type(exc).__name__,
        path=request.url.path,
        method=request.method
    )
    
    # Don't expose internal errors in production
    if settings.is_production:
        message = "Internal server error"
    else:
        message = str(exc)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": message,
            "timestamp": time.time()
        }
    )


# Include routers
app.include_router(api_v1_router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Multimodal RAG Chatbot API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "health_check": "/api/v1/health/",
        "environment": settings.environment
    }


# Development server runner
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.logging.level.lower(),
        access_log=True
    )
