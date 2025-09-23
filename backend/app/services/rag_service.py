"""
Main RAG service that orchestrates document processing, embeddings, vector storage, and generation
"""
import asyncio
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import chromadb
from chromadb.config import Settings
import numpy as np
import uuid

from .document_processor import DocumentProcessor, ProcessedDocument
from .embedding_service import EmbeddingService
from .model_service import ModelService
from .template_service import TemplateService
from ..models.enums import EmbeddingModel, TemplateType
from ..models.schemas import (
    ChatRequest, ChatResponse, DocumentUploadResponse, 
    SearchRequest, SearchResponse, SearchResult, DocumentInfo
)
from ..core.exceptions import RAGException, VectorStoreError, DocumentProcessingError
from ..utils.logger import get_logger, PerformanceTimer
from ..utils.helpers import retry_async

logger = get_logger(__name__)


class RAGService:
    """Main RAG service orchestrating all components"""
    
    def __init__(
        self,
        chroma_db_path: str = "./data/chroma_db",
        collection_name: str = "multimodal_rag",
        embedding_service: Optional[EmbeddingService] = None,
        model_service: Optional[ModelService] = None,
        template_service: Optional[TemplateService] = None,
        document_processor: Optional[DocumentProcessor] = None,
        embedding_model: str = EmbeddingModel.MINILM_L6_V2.value,
        similarity_threshold: float = 0.7,
        top_k_results: int = 5
    ):
        self.chroma_db_path = Path(chroma_db_path)
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.similarity_threshold = similarity_threshold
        self.top_k_results = top_k_results
        
        # Initialize services
        self.embedding_service = embedding_service or EmbeddingService()
        self.model_service = model_service or ModelService()
        self.template_service = template_service or TemplateService(Path("./config/templates"))
        self.document_processor = document_processor or DocumentProcessor()
        
        # Initialize ChromaDB
        self._initialize_vector_store()
        
        # Document metadata storage
        self._documents: Dict[str, DocumentInfo] = {}
        
        logger.info(
            "RAG service initialized",
            chroma_db_path=str(self.chroma_db_path),
            collection_name=collection_name,
            embedding_model=embedding_model,
            similarity_threshold=similarity_threshold
        )
    
    def _initialize_vector_store(self) -> None:
        """Initialize ChromaDB vector store"""
        try:
            self.chroma_db_path.mkdir(parents=True, exist_ok=True)
            
            # Initialize ChromaDB client with persistent storage
            self.chroma_client = chromadb.PersistentClient(
                path=str(self.chroma_db_path),
                settings=Settings(
                    anonymized_telemetry=False,
                    is_persistent=True
                )
            )
            
            # Get or create collection
            try:
                self.collection = self.chroma_client.get_collection(name=self.collection_name)
                logger.info(f"Loaded existing collection: {self.collection_name}")
            except ValueError:
                # Collection doesn't exist, create it
                self.collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Multimodal RAG collection"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
                
        except Exception as e:
            raise VectorStoreError(f"Failed to initialize vector store: {str(e)}")
    
    async def process_and_store_document(
        self,
        file_content: bytes,
        filename: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> DocumentUploadResponse:
        """
        Process a document and store its embeddings in the vector database
        
        Args:
            file_content: Raw file content bytes
            filename: Original filename
            description: Optional description
            tags: Optional tags for categorization
            
        Returns:
            DocumentUploadResponse with processing status
            
        Raises:
            DocumentProcessingError: If processing fails
        """
        document_id = self._generate_document_id(filename, file_content)
        
        try:
            with PerformanceTimer(logger, f"process_and_store_document_{filename}"):
                # Process document
                processed_doc = await self.document_processor.process_document(
                    file_content=file_content,
                    filename=filename,
                    document_id=document_id,
                    additional_metadata={
                        "description": description,
                        "tags": tags or []
                    }
                )
                
                # Generate embeddings for all chunks
                chunk_texts = [chunk.content for chunk in processed_doc.chunks]
                embeddings = await self.embedding_service.generate_batch_embeddings(
                    texts=chunk_texts,
                    model_name=self.embedding_model
                )
                
                # Prepare data for ChromaDB
                chunk_ids = [chunk.chunk_id for chunk in processed_doc.chunks]
                chunk_metadatas = [chunk.metadata for chunk in processed_doc.chunks]
                
                # Store in vector database
                await self._store_embeddings_batch(
                    ids=chunk_ids,
                    embeddings=embeddings,
                    documents=chunk_texts,
                    metadatas=chunk_metadatas
                )
                
                # Store document metadata
                doc_info = DocumentInfo(
                    id=document_id,
                    filename=filename,
                    document_type=processed_doc.document_type,
                    size=len(file_content),
                    upload_timestamp=datetime.utcnow(),
                    processing_status="completed",
                    chunk_count=len(processed_doc.chunks),
                    description=description,
                    tags=tags or [],
                    metadata=processed_doc.metadata
                )
                
                self._documents[document_id] = doc_info
                
                logger.info(
                    "Document processed and stored successfully",
                    document_id=document_id,
                    filename=filename,
                    chunks=len(processed_doc.chunks),
                    processing_time=processed_doc.processing_time
                )
                
                return DocumentUploadResponse(
                    document_id=document_id,
                    filename=filename,
                    status="completed",
                    message=f"Successfully processed {len(processed_doc.chunks)} chunks",
                    upload_timestamp=datetime.utcnow()
                )
                
        except Exception as e:
            logger.error(
                "Document processing failed",
                document_id=document_id,
                filename=filename,
                error=str(e)
            )
            
            # Store failed document info
            doc_info = DocumentInfo(
                id=document_id,
                filename=filename,
                document_type="unknown",
                size=len(file_content),
                upload_timestamp=datetime.utcnow(),
                processing_status="failed",
                chunk_count=0,
                description=description,
                tags=tags or [],
                metadata={"error": str(e)}
            )
            
            self._documents[document_id] = doc_info
            
            return DocumentUploadResponse(
                document_id=document_id,
                filename=filename,
                status="failed",
                message=f"Processing failed: {str(e)}",
                upload_timestamp=datetime.utcnow()
            )
    
    async def search_similar_documents(
        self,
        query: str,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> SearchResponse:
        """
        Search for similar documents based on query
        
        Args:
            query: Search query
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            filter_metadata: Optional metadata filters
            
        Returns:
            SearchResponse with similar documents
            
        Raises:
            VectorStoreError: If search fails
        """
        start_time = datetime.utcnow()
        
        try:
            top_k = top_k or self.top_k_results
            similarity_threshold = similarity_threshold or self.similarity_threshold
            
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(
                text=query,
                model_name=self.embedding_model
            )
            
            # Search in vector database
            results = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.collection.query(
                    query_embeddings=[query_embedding.tolist()],
                    n_results=top_k,
                    where=filter_metadata
                )
            )
            
            # Process results
            search_results = []
            documents = results.get('documents', [[]])[0]
            metadatas = results.get('metadatas', [[]])[0]
            distances = results.get('distances', [[]])[0]
            ids = results.get('ids', [[]])[0]
            
            for i, (doc, metadata, distance, doc_id) in enumerate(
                zip(documents, metadatas, distances, ids)
            ):
                # Convert distance to similarity score (assuming cosine distance)
                similarity_score = 1.0 - distance
                
                # Filter by similarity threshold
                if similarity_score >= similarity_threshold:
                    search_result = SearchResult(
                        content=doc,
                        metadata=metadata,
                        similarity_score=similarity_score,
                        document_id=metadata.get('document_id', 'unknown'),
                        chunk_id=doc_id
                    )
                    search_results.append(search_result)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            logger.info(
                "Document search completed",
                query_length=len(query),
                results_found=len(search_results),
                processing_time=processing_time
            )
            
            return SearchResponse(
                results=search_results,
                query=query,
                total_results=len(search_results),
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Document search failed: {str(e)}")
            raise VectorStoreError(f"Failed to search documents: {str(e)}")
    
    async def generate_rag_response(self, request: ChatRequest) -> ChatResponse:
        """
        Generate response using RAG pipeline
        
        Args:
            request: Chat request with user message and parameters
            
        Returns:
            ChatResponse with generated answer and sources
            
        Raises:
            RAGException: If RAG generation fails
        """
        try:
            with PerformanceTimer(logger, "generate_rag_response"):
                # Search for relevant documents
                if request.include_context:
                    search_response = await self.search_similar_documents(
                        query=request.message,
                        top_k=request.context_limit,
                        similarity_threshold=self.similarity_threshold
                    )
                    
                    context_documents = [result.content for result in search_response.results]
                    sources = [
                        {
                            "document_id": result.document_id,
                            "chunk_id": result.chunk_id,
                            "similarity_score": result.similarity_score,
                            "content_preview": result.content[:200] + "..." if len(result.content) > 200 else result.content
                        }
                        for result in search_response.results
                    ]
                else:
                    context_documents = []
                    sources = []
                
                # Generate response using model service
                response = await self.model_service.generate_response(
                    request=request,
                    context_documents=context_documents
                )
                
                # Add sources information
                response.sources = sources
                response.context_documents = [
                    doc[:100] + "..." if len(doc) > 100 else doc 
                    for doc in context_documents
                ]
                
                logger.info(
                    "RAG response generated successfully",
                    conversation_id=response.conversation_id,
                    context_docs_used=len(context_documents),
                    sources_found=len(sources),
                    processing_time=response.processing_time
                )
                
                return response
                
        except Exception as e:
            logger.error(f"RAG response generation failed: {str(e)}")
            raise RAGException(f"Failed to generate RAG response: {str(e)}")
    
    async def get_document_list(
        self,
        page: int = 1,
        page_size: int = 10,
        status_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get list of processed documents
        
        Args:
            page: Page number (1-based)
            page_size: Number of documents per page
            status_filter: Optional status filter
            
        Returns:
            Dictionary with documents list and metadata
        """
        documents = list(self._documents.values())
        
        # Apply status filter
        if status_filter:
            documents = [doc for doc in documents if doc.processing_status == status_filter]
        
        # Sort by upload timestamp (newest first)
        documents.sort(key=lambda x: x.upload_timestamp, reverse=True)
        
        # Pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_documents = documents[start_idx:end_idx]
        
        return {
            "documents": page_documents,
            "total_count": len(documents),
            "page": page,
            "page_size": page_size,
            "total_pages": (len(documents) + page_size - 1) // page_size
        }
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete a document and its embeddings
        
        Args:
            document_id: ID of document to delete
            
        Returns:
            True if deleted successfully
            
        Raises:
            VectorStoreError: If deletion fails
        """
        try:
            # Get all chunk IDs for this document
            doc_info = self._documents.get(document_id)
            if not doc_info:
                return False
            
            # Query ChromaDB for chunks belonging to this document
            results = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.collection.get(
                    where={"document_id": document_id}
                )
            )
            
            chunk_ids = results.get('ids', [])
            
            # Delete from ChromaDB
            if chunk_ids:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.collection.delete(ids=chunk_ids)
                )
            
            # Remove from documents storage
            self._documents.pop(document_id, None)
            
            logger.info(
                "Document deleted successfully",
                document_id=document_id,
                chunks_deleted=len(chunk_ids)
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Document deletion failed: {str(e)}")
            raise VectorStoreError(f"Failed to delete document: {str(e)}")
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the document collection"""
        try:
            # Get collection count
            collection_count = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.collection.count()
            )
            
            # Calculate document statistics
            total_documents = len(self._documents)
            completed_documents = sum(
                1 for doc in self._documents.values() 
                if doc.processing_status == "completed"
            )
            failed_documents = sum(
                1 for doc in self._documents.values() 
                if doc.processing_status == "failed"
            )
            
            total_chunks = sum(
                doc.chunk_count for doc in self._documents.values()
                if doc.processing_status == "completed"
            )
            
            # Document type distribution
            type_distribution = {}
            for doc in self._documents.values():
                doc_type = doc.document_type
                type_distribution[doc_type] = type_distribution.get(doc_type, 0) + 1
            
            return {
                "total_documents": total_documents,
                "completed_documents": completed_documents,
                "failed_documents": failed_documents,
                "total_chunks": total_chunks,
                "vector_count": collection_count,
                "embedding_model": self.embedding_model,
                "collection_name": self.collection_name,
                "document_type_distribution": type_distribution,
                "similarity_threshold": self.similarity_threshold,
                "top_k_results": self.top_k_results
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {str(e)}")
            return {}
    
    @retry_async(max_retries=3, delay=1.0)
    async def _store_embeddings_batch(
        self,
        ids: List[str],
        embeddings: List[np.ndarray],
        documents: List[str],
        metadatas: List[Dict[str, Any]]
    ) -> None:
        """Store embeddings in ChromaDB with retry logic"""
        try:
            # Convert numpy arrays to lists for ChromaDB
            embeddings_list = [emb.tolist() for emb in embeddings]
            
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.collection.add(
                    ids=ids,
                    embeddings=embeddings_list,
                    documents=documents,
                    metadatas=metadatas
                )
            )
            
        except Exception as e:
            raise VectorStoreError(f"Failed to store embeddings: {str(e)}")
    
    def _generate_document_id(self, filename: str, content: bytes) -> str:
        """Generate unique document ID"""
        # Use filename and content hash for uniqueness
        content_hash = hashlib.sha256(content).hexdigest()[:16]
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{content_hash}_{filename.replace(' ', '_')}"
    
    async def health_check(self) -> Dict[str, bool]:
        """Check health of all RAG components"""
        health_status = {}
        
        # Check vector store
        try:
            await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.collection.count()
                ),
                timeout=5
            )
            health_status["vector_store"] = True
        except Exception:
            health_status["vector_store"] = False
        
        # Check embedding service
        try:
            test_embedding = await asyncio.wait_for(
                self.embedding_service.generate_embedding("test", self.embedding_model),
                timeout=10
            )
            health_status["embedding_service"] = len(test_embedding) > 0
        except Exception:
            health_status["embedding_service"] = False
        
        # Check model service
        model_health = await self.model_service.health_check()
        health_status.update(model_health)
        
        return health_status
