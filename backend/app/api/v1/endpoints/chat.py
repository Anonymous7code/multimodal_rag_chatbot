"""
Chat endpoints for RAG conversations
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator
import json

from ...models.schemas import ChatRequest, ChatResponse, ErrorResponse
from ...core.dependencies import get_rag_service, get_request_logger, setup_request_context
from ...core.exceptions import RAGException, ModelError
from ...services.rag_service import RAGService
from ...utils.logger import RequestLogger

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger),
    request_id: str = Depends(setup_request_context)
) -> ChatResponse:
    """
    Generate response using RAG pipeline
    
    - **message**: User message/question
    - **conversation_id**: Optional conversation ID for context
    - **model_provider**: Model provider to use (gemini/ollama)
    - **template_type**: Prompt template type
    - **temperature**: Generation temperature (0.0-2.0)
    - **max_tokens**: Maximum tokens in response
    - **include_context**: Whether to include retrieved context
    - **context_limit**: Maximum number of context documents
    - **response_format**: Response format (text/json/markdown)
    """
    try:
        logger.info(
            "Chat request received",
            message_length=len(request.message),
            model_provider=request.model_provider,
            template_type=request.template_type,
            include_context=request.include_context,
            request_id=request_id
        )
        
        # Validate request
        if not request.message.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message cannot be empty"
            )
        
        # Generate RAG response
        response = await rag_service.generate_rag_response(request)
        
        logger.info(
            "Chat response generated",
            conversation_id=response.conversation_id,
            model_used=response.model_used,
            processing_time=response.processing_time,
            context_docs=len(response.context_documents),
            sources=len(response.sources)
        )
        
        return response
        
    except RAGException as e:
        logger.error(f"RAG processing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG processing failed: {str(e)}"
        )
    except ModelError as e:
        logger.error(f"Model error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Model service error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error in chat: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger),
    request_id: str = Depends(setup_request_context)
) -> StreamingResponse:
    """
    Generate streaming response using RAG pipeline
    
    Returns Server-Sent Events (SSE) stream with response chunks.
    """
    try:
        logger.info(
            "Streaming chat request received",
            message_length=len(request.message),
            model_provider=request.model_provider,
            request_id=request_id
        )
        
        # Validate request
        if not request.message.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message cannot be empty"
            )
        
        # Set streaming flag
        request.stream = True
        
        async def generate_stream() -> AsyncGenerator[str, None]:
            try:
                # First, get context documents if needed
                context_documents = []
                if request.include_context:
                    search_response = await rag_service.search_similar_documents(
                        query=request.message,
                        top_k=request.context_limit,
                        similarity_threshold=rag_service.similarity_threshold
                    )
                    context_documents = [result.content for result in search_response.results]
                
                # Generate streaming response
                async for chunk in rag_service.model_service.generate_streaming_response(
                    request, context_documents
                ):
                    # Format as SSE
                    data = json.dumps({"content": chunk, "type": "content"})
                    yield f"data: {data}\n\n"
                
                # Send completion marker
                completion_data = json.dumps({
                    "type": "completion",
                    "conversation_id": request.conversation_id or "new",
                    "context_docs_count": len(context_documents)
                })
                yield f"data: {completion_data}\n\n"
                
            except Exception as e:
                error_data = json.dumps({
                    "type": "error", 
                    "error": str(e)
                })
                yield f"data: {error_data}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except Exception as e:
        logger.error(f"Streaming chat error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/models")
async def get_available_models(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
):
    """Get list of available models for chat"""
    try:
        models_response = await rag_service.model_service.get_available_models()
        return models_response
        
    except Exception as e:
        logger.error(f"Error getting available models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get available models"
        )


@router.get("/templates")
async def get_available_templates(
    rag_service: RAGService = Depends(get_rag_service),
    logger: RequestLogger = Depends(get_request_logger)
):
    """Get list of available prompt templates"""
    try:
        templates = await rag_service.template_service.list_templates()
        return {"templates": templates}
        
    except Exception as e:
        logger.error(f"Error getting templates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get templates"
        )
