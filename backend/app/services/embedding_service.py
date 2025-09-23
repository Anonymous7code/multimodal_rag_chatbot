"""
Embedding service for generating vector embeddings from text
"""
import asyncio
import hashlib
from typing import List, Dict, Any, Optional, Union, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from tenacity import retry, stop_after_attempt, wait_exponential
import openai

from ..models.enums import EmbeddingModel
from ..models.schemas import EmbeddingRequest, EmbeddingResponse
from ..core.exceptions import EmbeddingError, ConfigurationError
from ..utils.logger import get_logger, PerformanceTimer
from ..utils.helpers import retry_async

logger = get_logger(__name__)


class EmbeddingCache:
    """Simple in-memory cache for embeddings"""
    
    def __init__(self, max_size: int = 10000):
        self.cache: Dict[str, np.ndarray] = {}
        self.max_size = max_size
        self.access_count: Dict[str, int] = {}
    
    def _get_cache_key(self, text: str, model: str) -> str:
        """Generate cache key for text and model combination"""
        combined = f"{model}:{text}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def get(self, text: str, model: str) -> Optional[np.ndarray]:
        """Get embedding from cache"""
        key = self._get_cache_key(text, model)
        if key in self.cache:
            self.access_count[key] = self.access_count.get(key, 0) + 1
            return self.cache[key]
        return None
    
    def put(self, text: str, model: str, embedding: np.ndarray) -> None:
        """Store embedding in cache"""
        if len(self.cache) >= self.max_size:
            # Remove least recently used items
            items_to_remove = sorted(
                self.access_count.items(), 
                key=lambda x: x[1]
            )[:self.max_size // 10]  # Remove 10% of cache
            
            for key, _ in items_to_remove:
                self.cache.pop(key, None)
                self.access_count.pop(key, None)
        
        key = self._get_cache_key(text, model)
        self.cache[key] = embedding
        self.access_count[key] = 0


class EmbeddingService:
    """Service for generating text embeddings using various models"""
    
    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        cache_size: int = 10000,
        max_batch_size: int = 32
    ):
        self.openai_api_key = openai_api_key
        self.max_batch_size = max_batch_size
        self.cache = EmbeddingCache(cache_size)
        
        # Initialize model storage
        self._loaded_models: Dict[str, SentenceTransformer] = {}
        self._model_dimensions: Dict[str, int] = {}
        
        # Configure OpenAI if API key is provided
        if openai_api_key:
            openai.api_key = openai_api_key
        
        logger.info(
            "Embedding service initialized",
            cache_size=cache_size,
            max_batch_size=max_batch_size,
            openai_configured=bool(openai_api_key)
        )
    
    async def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available embedding models with their information"""
        models = [
            {
                "name": EmbeddingModel.MINILM_L6_V2.value,
                "type": "sentence_transformer",
                "dimensions": 384,
                "description": "Lightweight model, good for general purposes",
                "max_seq_length": 256,
                "multilingual": False
            },
            {
                "name": EmbeddingModel.MPNET_BASE_V2.value,
                "type": "sentence_transformer", 
                "dimensions": 768,
                "description": "High quality embeddings, slower than MiniLM",
                "max_seq_length": 384,
                "multilingual": False
            },
            {
                "name": EmbeddingModel.DISTILBERT_BASE.value,
                "type": "sentence_transformer",
                "dimensions": 768,
                "description": "Good balance of speed and quality",
                "max_seq_length": 512,
                "multilingual": False
            }
        ]
        
        # Add OpenAI models if API key is configured
        if self.openai_api_key:
            openai_models = [
                {
                    "name": EmbeddingModel.OPENAI_ADA_002.value,
                    "type": "openai",
                    "dimensions": 1536,
                    "description": "OpenAI Ada v2 embeddings (legacy)",
                    "max_seq_length": 8191,
                    "multilingual": True
                },
                {
                    "name": EmbeddingModel.OPENAI_3_SMALL.value,
                    "type": "openai",
                    "dimensions": 1536,
                    "description": "OpenAI text-embedding-3-small",
                    "max_seq_length": 8191,
                    "multilingual": True
                },
                {
                    "name": EmbeddingModel.OPENAI_3_LARGE.value,
                    "type": "openai",
                    "dimensions": 3072,
                    "description": "OpenAI text-embedding-3-large (highest quality)",
                    "max_seq_length": 8191,
                    "multilingual": True
                }
            ]
            models.extend(openai_models)
        
        return models
    
    async def load_model(self, model_name: str) -> None:
        """Load a sentence transformer model into memory"""
        if model_name in self._loaded_models:
            return
        
        if model_name.startswith("text-embedding"):
            # OpenAI model, no loading required
            return
        
        try:
            with PerformanceTimer(logger, f"load_model_{model_name}"):
                # Load in a separate thread to avoid blocking
                model = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: SentenceTransformer(model_name)
                )
                
                self._loaded_models[model_name] = model
                self._model_dimensions[model_name] = model.get_sentence_embedding_dimension()
                
                logger.info(
                    "Model loaded successfully",
                    model_name=model_name,
                    dimensions=self._model_dimensions[model_name]
                )
                
        except Exception as e:
            raise EmbeddingError(f"Failed to load model {model_name}: {str(e)}")
    
    async def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """Get information about a specific model"""
        available_models = await self.get_available_models()
        
        for model_info in available_models:
            if model_info["name"] == model_name:
                return model_info
        
        raise EmbeddingError(f"Unknown model: {model_name}")
    
    @retry_async(max_retries=3, delay=1.0)
    async def generate_embedding(
        self,
        text: str,
        model_name: str = EmbeddingModel.MINILM_L6_V2.value,
        normalize: bool = True
    ) -> np.ndarray:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text to embed
            model_name: Name of the embedding model to use
            normalize: Whether to normalize the embedding vector
            
        Returns:
            Normalized embedding vector as numpy array
            
        Raises:
            EmbeddingError: If embedding generation fails
        """
        if not text or not text.strip():
            raise EmbeddingError("Cannot generate embedding for empty text")
        
        # Check cache first
        cached_embedding = self.cache.get(text, model_name)
        if cached_embedding is not None:
            logger.debug("Embedding retrieved from cache", model=model_name, text_len=len(text))
            return cached_embedding
        
        try:
            with PerformanceTimer(logger, f"generate_embedding_{model_name}"):
                if model_name.startswith("text-embedding"):
                    # OpenAI embedding
                    embedding = await self._generate_openai_embedding(text, model_name)
                else:
                    # Sentence transformer embedding
                    embedding = await self._generate_sentence_transformer_embedding(
                        text, model_name, normalize
                    )
                
                # Cache the result
                self.cache.put(text, model_name, embedding)
                
                logger.debug(
                    "Embedding generated successfully",
                    model=model_name,
                    text_len=len(text),
                    embedding_dim=len(embedding)
                )
                
                return embedding
                
        except Exception as e:
            logger.error(
                "Embedding generation failed",
                model=model_name,
                text_len=len(text),
                error=str(e)
            )
            raise EmbeddingError(f"Failed to generate embedding: {str(e)}")
    
    async def generate_batch_embeddings(
        self,
        texts: List[str],
        model_name: str = EmbeddingModel.MINILM_L6_V2.value,
        normalize: bool = True,
        batch_size: Optional[int] = None
    ) -> List[np.ndarray]:
        """
        Generate embeddings for multiple texts efficiently
        
        Args:
            texts: List of texts to embed
            model_name: Name of the embedding model to use
            normalize: Whether to normalize the embedding vectors
            batch_size: Batch size for processing (uses default if None)
            
        Returns:
            List of embedding vectors
            
        Raises:
            EmbeddingError: If batch embedding generation fails
        """
        if not texts:
            return []
        
        if batch_size is None:
            batch_size = self.max_batch_size
        
        all_embeddings = []
        
        # Process in batches
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            
            # Check cache for each text
            batch_embeddings = []
            texts_to_process = []
            indices_to_process = []
            
            for j, text in enumerate(batch_texts):
                cached = self.cache.get(text, model_name)
                if cached is not None:
                    batch_embeddings.append((j, cached))
                else:
                    texts_to_process.append(text)
                    indices_to_process.append(j)
            
            # Generate embeddings for uncached texts
            if texts_to_process:
                try:
                    if model_name.startswith("text-embedding"):
                        new_embeddings = await self._generate_openai_batch_embeddings(
                            texts_to_process, model_name
                        )
                    else:
                        new_embeddings = await self._generate_sentence_transformer_batch_embeddings(
                            texts_to_process, model_name, normalize
                        )
                    
                    # Cache and add to results
                    for k, embedding in enumerate(new_embeddings):
                        text = texts_to_process[k]
                        original_index = indices_to_process[k]
                        self.cache.put(text, model_name, embedding)
                        batch_embeddings.append((original_index, embedding))
                        
                except Exception as e:
                    logger.error(
                        "Batch embedding generation failed",
                        model=model_name,
                        batch_size=len(texts_to_process),
                        error=str(e)
                    )
                    raise EmbeddingError(f"Failed to generate batch embeddings: {str(e)}")
            
            # Sort by original index and add to results
            batch_embeddings.sort(key=lambda x: x[0])
            all_embeddings.extend([emb for _, emb in batch_embeddings])
        
        logger.info(
            "Batch embeddings generated successfully",
            model=model_name,
            total_texts=len(texts),
            batches=len(range(0, len(texts), batch_size))
        )
        
        return all_embeddings
    
    async def _generate_openai_embedding(self, text: str, model_name: str) -> np.ndarray:
        """Generate embedding using OpenAI API"""
        if not self.openai_api_key:
            raise ConfigurationError("OpenAI API key not configured")
        
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: openai.embeddings.create(
                    input=text,
                    model=model_name
                )
            )
            
            embedding = np.array(response.data[0].embedding, dtype=np.float32)
            return embedding
            
        except Exception as e:
            raise EmbeddingError(f"OpenAI embedding generation failed: {str(e)}")
    
    async def _generate_openai_batch_embeddings(
        self, 
        texts: List[str], 
        model_name: str
    ) -> List[np.ndarray]:
        """Generate batch embeddings using OpenAI API"""
        if not self.openai_api_key:
            raise ConfigurationError("OpenAI API key not configured")
        
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: openai.embeddings.create(
                    input=texts,
                    model=model_name
                )
            )
            
            embeddings = []
            for item in response.data:
                embedding = np.array(item.embedding, dtype=np.float32)
                embeddings.append(embedding)
            
            return embeddings
            
        except Exception as e:
            raise EmbeddingError(f"OpenAI batch embedding generation failed: {str(e)}")
    
    async def _generate_sentence_transformer_embedding(
        self,
        text: str,
        model_name: str,
        normalize: bool
    ) -> np.ndarray:
        """Generate embedding using SentenceTransformer"""
        # Ensure model is loaded
        await self.load_model(model_name)
        model = self._loaded_models[model_name]
        
        # Generate embedding in thread pool
        embedding = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.encode(text, normalize_embeddings=normalize)
        )
        
        return embedding.astype(np.float32)
    
    async def _generate_sentence_transformer_batch_embeddings(
        self,
        texts: List[str],
        model_name: str,
        normalize: bool
    ) -> List[np.ndarray]:
        """Generate batch embeddings using SentenceTransformer"""
        # Ensure model is loaded
        await self.load_model(model_name)
        model = self._loaded_models[model_name]
        
        # Generate embeddings in thread pool
        embeddings = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.encode(texts, normalize_embeddings=normalize, batch_size=self.max_batch_size)
        )
        
        return [emb.astype(np.float32) for emb in embeddings]
    
    async def get_embedding_dimension(self, model_name: str) -> int:
        """Get the dimension of embeddings for a specific model"""
        model_info = await self.get_model_info(model_name)
        return model_info["dimensions"]
    
    async def similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray,
        method: str = "cosine"
    ) -> float:
        """
        Calculate similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            method: Similarity method ("cosine", "dot", "euclidean")
            
        Returns:
            Similarity score
        """
        if method == "cosine":
            # Cosine similarity
            dot_product = np.dot(embedding1, embedding2)
            norm1 = np.linalg.norm(embedding1)
            norm2 = np.linalg.norm(embedding2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        
        elif method == "dot":
            # Dot product
            return np.dot(embedding1, embedding2)
        
        elif method == "euclidean":
            # Euclidean distance (converted to similarity)
            distance = np.linalg.norm(embedding1 - embedding2)
            return 1.0 / (1.0 + distance)
        
        else:
            raise ValueError(f"Unknown similarity method: {method}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "cache_size": len(self.cache.cache),
            "max_cache_size": self.cache.max_size,
            "cache_usage": len(self.cache.cache) / self.cache.max_size,
            "total_accesses": sum(self.cache.access_count.values())
        }
    
    def clear_cache(self) -> None:
        """Clear the embedding cache"""
        self.cache.cache.clear()
        self.cache.access_count.clear()
        logger.info("Embedding cache cleared")
