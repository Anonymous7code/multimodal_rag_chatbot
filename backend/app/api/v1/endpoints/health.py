"""
Health check endpoints
"""
from fastapi import APIRouter, Depends
from datetime import datetime
from typing import Dict, Any

from ...models.schemas import HealthResponse
from ...core.dependencies import get_rag_service, get_request_logger
from ...services.rag_service import RAGService
from ...utils.logger import RequestLogger

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/", response_model=HealthResponse)
async def health_check(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
) -> HealthResponse:
    """
    Basic health check endpoint
    """
    logger.info("Health check requested")
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="1.0.0",
        services={"api": True}
    )


@router.get("/detailed", response_model=Dict[str, Any])
async def detailed_health_check(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
) -> Dict[str, Any]:
    """
    Detailed health check with service status
    """
    logger.info("Detailed health check requested")
    
    try:
        # Check all RAG components
        health_status = await rag_service.health_check()
        
        # Get collection stats
        stats = await rag_service.get_collection_stats()
        
        overall_status = all(health_status.values())
        
        return {
            "status": "healthy" if overall_status else "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "services": health_status,
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "error": str(e),
            "services": {"api": False}
        }
