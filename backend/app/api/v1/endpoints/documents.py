"""
Document management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from typing import List, Optional
import aiofiles

from ...models.schemas import (
    DocumentUploadResponse, DocumentListResponse, DocumentInfo,
    SearchRequest, SearchResponse, SuccessResponse, ErrorResponse
)
from ...core.dependencies import get_rag_service, get_request_logger, setup_request_context
from ...core.exceptions import DocumentProcessingError, VectorStoreError, FileSizeError, FileFormatError
from ...services.rag_service import RAGService
from ...utils.logger import RequestLogger
from ...utils.helpers import validate_file_size, detect_file_type

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),  # JSON string of tags
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger),
    request_id: str = Depends(setup_request_context)
) -> DocumentUploadResponse:
    """
    Upload and process a document
    
    - **file**: Document file to upload
    - **description**: Optional description of the document
    - **tags**: Optional comma-separated tags for categorization
    """
    try:
        logger.info(
            "Document upload started",
            filename=file.filename,
            content_type=file.content_type,
            request_id=request_id
        )
        
        # Validate file
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No filename provided"
            )
        
        # Read file content
        file_content = await file.read()
        file_size = len(file_content)
        
        # Validate file size (50MB default limit)
        try:
            validate_file_size(file_size, max_size_mb=50)
        except FileSizeError as e:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=str(e)
            )
        
        # Parse tags
        tag_list = []
        if tags:
            try:
                import json
                tag_list = json.loads(tags) if tags.startswith('[') else [t.strip() for t in tags.split(',')]
            except:
                tag_list = [t.strip() for t in tags.split(',') if t.strip()]
        
        # Process and store document
        response = await rag_service.process_and_store_document(
            file_content=file_content,
            filename=file.filename,
            description=description,
            tags=tag_list
        )
        
        logger.info(
            "Document upload completed",
            document_id=response.document_id,
            filename=response.filename,
            status=response.status,
            file_size=file_size
        )
        
        return response
        
    except FileFormatError as e:
        logger.error(f"Unsupported file format: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: {str(e)}"
        )
    except DocumentProcessingError as e:
        logger.error(f"Document processing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Document upload error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document upload failed"
        )


@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 10,
    status_filter: Optional[str] = None,
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
) -> DocumentListResponse:
    """
    List uploaded documents with pagination
    
    - **page**: Page number (1-based)
    - **page_size**: Number of documents per page
    - **status_filter**: Filter by processing status
    """
    try:
        result = await rag_service.get_document_list(
            page=page,
            page_size=page_size,
            status_filter=status_filter
        )
        
        logger.info(
            "Document list retrieved",
            page=page,
            page_size=page_size,
            total_count=result["total_count"]
        )
        
        return DocumentListResponse(
            documents=result["documents"],
            total_count=result["total_count"],
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve documents"
        )


@router.delete("/{document_id}", response_model=SuccessResponse)
async def delete_document(
    document_id: str,
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
) -> SuccessResponse:
    """Delete a document and its embeddings"""
    try:
        success = await rag_service.delete_document(document_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        logger.info("Document deleted", document_id=document_id)
        
        return SuccessResponse(
            message="Document deleted successfully",
            data={"document_id": document_id}
        )
        
    except VectorStoreError as e:
        logger.error(f"Vector store error during deletion: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document deletion failed"
        )


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
) -> SearchResponse:
    """
    Search for similar documents
    
    - **query**: Search query
    - **top_k**: Number of results to return
    - **similarity_threshold**: Minimum similarity score
    - **filter_metadata**: Optional metadata filters
    """
    try:
        logger.info(
            "Document search request",
            query_length=len(request.query),
            top_k=request.top_k,
            similarity_threshold=request.similarity_threshold
        )
        
        if not request.query.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Search query cannot be empty"
            )
        
        response = await rag_service.search_similar_documents(
            query=request.query,
            top_k=request.top_k,
            similarity_threshold=request.similarity_threshold,
            filter_metadata=request.filter_metadata
        )
        
        logger.info(
            "Document search completed",
            results_found=len(response.results),
            processing_time=response.processing_time
        )
        
        return response
        
    except VectorStoreError as e:
        logger.error(f"Vector store search error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Document search error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document search failed"
        )


@router.get("/stats")
async def get_collection_stats(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
):
    """Get statistics about the document collection"""
    try:
        stats = await rag_service.get_collection_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error getting collection stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get collection statistics"
        )


@router.get("/supported-formats")
async def get_supported_formats(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
):
    """Get list of supported file formats"""
    try:
        formats = await rag_service.document_processor.get_supported_formats()
        return {
            "supported_formats": formats,
            "max_file_size_mb": 50,
            "description": "Supported file formats for document upload"
        }
        
    except Exception as e:
        logger.error(f"Error getting supported formats: {str(e)}")
        return {
            "supported_formats": ["pdf", "docx", "txt", "xlsx", "csv", "jpg", "png"],
            "max_file_size_mb": 50,
            "description": "Default supported formats"
        }
