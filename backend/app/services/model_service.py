"""
Model service for interacting with various LLM providers (Gemini, Ollama, OpenAI)
"""
import json
import asyncio
import httpx
from typing import List, Dict, Any, Optional, AsyncGenerator, Union
from datetime import datetime

# Google Gemini
try:
    import google.generativeai as genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Ollama
import ollama

from ..models.enums import ModelProvider, ResponseFormat
from ..models.schemas import ChatRequest, ChatResponse, ModelInfo, ModelListResponse
from ..core.exceptions import ModelError, ConfigurationError
from ..utils.logger import get_logger, PerformanceTimer
from ..utils.helpers import retry_async

logger = get_logger(__name__)


class ModelService:
    """Service for interacting with various LLM providers"""
    
    def __init__(
        self,
        gemini_api_key: Optional[str] = None,
        ollama_base_url: str = "http://localhost:11434",
        openai_api_key: Optional[str] = None,
        default_provider: ModelProvider = ModelProvider.GEMINI,
        request_timeout: int = 300
    ):
        self.gemini_api_key = gemini_api_key
        self.ollama_base_url = ollama_base_url
        self.openai_api_key = openai_api_key
        self.default_provider = default_provider
        self.request_timeout = request_timeout
        
        # Initialize providers
        self._setup_gemini()
        self._setup_ollama()
        
        # Available models cache
        self._available_models: Dict[ModelProvider, List[ModelInfo]] = {}
        self._last_model_refresh: Dict[ModelProvider, datetime] = {}
        
        logger.info(
            "Model service initialized",
            gemini_configured=bool(gemini_api_key and GEMINI_AVAILABLE),
            ollama_url=ollama_base_url,
            default_provider=default_provider.value
        )
    
    def _setup_gemini(self) -> None:
        """Setup Gemini AI client"""
        if self.gemini_api_key and GEMINI_AVAILABLE:
            try:
                genai.configure(api_key=self.gemini_api_key)
                self.gemini_client = genai.GenerativeModel('gemini-pro')
                logger.info("Gemini client configured successfully")
            except Exception as e:
                logger.warning(f"Failed to configure Gemini client: {str(e)}")
                self.gemini_client = None
        else:
            self.gemini_client = None
            if not GEMINI_AVAILABLE:
                logger.warning("Gemini SDK not available, install google-generativeai")
    
    def _setup_ollama(self) -> None:
        """Setup Ollama client"""
        try:
            # Test connection
            self.ollama_client = ollama.Client(host=self.ollama_base_url)
            logger.info("Ollama client configured successfully")
        except Exception as e:
            logger.warning(f"Failed to configure Ollama client: {str(e)}")
            self.ollama_client = None
    
    async def get_available_models(
        self,
        provider: Optional[ModelProvider] = None,
        refresh: bool = False
    ) -> ModelListResponse:
        """
        Get list of available models from specified provider(s)
        
        Args:
            provider: Specific provider to query (None for all)
            refresh: Force refresh of model list
            
        Returns:
            ModelListResponse with available models
        """
        all_models = []
        
        providers_to_check = [provider] if provider else list(ModelProvider)
        
        for prov in providers_to_check:
            if prov == ModelProvider.GEMINI:
                models = await self._get_gemini_models(refresh)
            elif prov == ModelProvider.OLLAMA:
                models = await self._get_ollama_models(refresh)
            else:
                continue  # Skip unsupported providers for now
            
            all_models.extend(models)
        
        # Determine default model
        default_model = "gemini-pro"
        if all_models:
            # Prefer the first available model from the default provider
            provider_models = [m for m in all_models if m.provider == self.default_provider]
            if provider_models:
                default_model = provider_models[0].name
            else:
                default_model = all_models[0].name
        
        return ModelListResponse(
            models=all_models,
            default_model=default_model
        )
    
    async def _get_gemini_models(self, refresh: bool = False) -> List[ModelInfo]:
        """Get available Gemini models"""
        if not self.gemini_client:
            return []
        
        cache_key = ModelProvider.GEMINI
        if not refresh and cache_key in self._available_models:
            last_refresh = self._last_model_refresh.get(cache_key)
            if last_refresh and (datetime.utcnow() - last_refresh).seconds < 3600:
                return self._available_models[cache_key]
        
        try:
            # Predefined Gemini models (API doesn't provide list endpoint)
            models = [
                ModelInfo(
                    name="gemini-pro",
                    provider=ModelProvider.GEMINI,
                    description="Gemini Pro - Text generation model",
                    context_length=32768,
                    supports_streaming=True,
                    supports_multimodal=False,
                    available=True
                ),
                ModelInfo(
                    name="gemini-pro-vision",
                    provider=ModelProvider.GEMINI,
                    description="Gemini Pro Vision - Multimodal model",
                    context_length=16384,
                    supports_streaming=True,
                    supports_multimodal=True,
                    available=True
                ),
                ModelInfo(
                    name="gemini-2.0-flash",
                    provider=ModelProvider.GEMINI,
                    description="Gemini 2.0 Flash - Latest fast model",
                    context_length=32768,
                    supports_streaming=True,
                    supports_multimodal=True,
                    available=True
                )
            ]
            
            self._available_models[cache_key] = models
            self._last_model_refresh[cache_key] = datetime.utcnow()
            
            return models
            
        except Exception as e:
            logger.error(f"Failed to get Gemini models: {str(e)}")
            return []
    
    async def _get_ollama_models(self, refresh: bool = False) -> List[ModelInfo]:
        """Get available Ollama models"""
        if not self.ollama_client:
            return []
        
        cache_key = ModelProvider.OLLAMA
        if not refresh and cache_key in self._available_models:
            last_refresh = self._last_model_refresh.get(cache_key)
            if last_refresh and (datetime.utcnow() - last_refresh).seconds < 300:  # 5 min cache
                return self._available_models[cache_key]
        
        try:
            # Get models from Ollama API
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.ollama_client.list()
            )
            
            models = []
            for model_data in response.get('models', []):
                model_info = ModelInfo(
                    name=model_data['name'],
                    provider=ModelProvider.OLLAMA,
                    description=f"Ollama model: {model_data.get('name', 'Unknown')}",
                    context_length=model_data.get('details', {}).get('parameter_size', 4096),
                    supports_streaming=True,
                    supports_multimodal=False,  # Would need to detect this
                    available=True
                )
                models.append(model_info)
            
            self._available_models[cache_key] = models
            self._last_model_refresh[cache_key] = datetime.utcnow()
            
            return models
            
        except Exception as e:
            logger.error(f"Failed to get Ollama models: {str(e)}")
            return []
    
    @retry_async(max_retries=3, delay=1.0)
    async def generate_response(
        self,
        request: ChatRequest,
        context_documents: Optional[List[str]] = None
    ) -> ChatResponse:
        """
        Generate response using specified model provider
        
        Args:
            request: Chat request with message and parameters
            context_documents: Optional context documents for RAG
            
        Returns:
            ChatResponse with generated text and metadata
            
        Raises:
            ModelError: If response generation fails
        """
        provider = request.model_provider or self.default_provider
        
        # Build the full prompt with context
        full_prompt = self._build_prompt_with_context(
            request.message,
            context_documents or [],
            request.template_type
        )
        
        start_time = datetime.utcnow()
        
        try:
            if provider == ModelProvider.GEMINI:
                response_text, model_used, tokens_used = await self._generate_gemini_response(
                    full_prompt,
                    request.temperature,
                    request.max_tokens
                )
            elif provider == ModelProvider.OLLAMA:
                response_text, model_used, tokens_used = await self._generate_ollama_response(
                    full_prompt,
                    request.temperature,
                    request.max_tokens
                )
            else:
                raise ModelError(f"Unsupported provider: {provider}")
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Format response based on requested format
            formatted_response = self._format_response(response_text, request.response_format)
            
            response = ChatResponse(
                response=formatted_response,
                conversation_id=request.conversation_id or self._generate_conversation_id(),
                model_used=model_used,
                template_used=request.template_type.value,
                processing_time=processing_time,
                tokens_used=tokens_used,
                context_documents=[doc[:100] + "..." if len(doc) > 100 else doc 
                                   for doc in (context_documents or [])],
                sources=[],
                metadata={
                    "provider": provider.value,
                    "temperature": request.temperature,
                    "max_tokens": request.max_tokens,
                    "context_length": len(full_prompt)
                }
            )
            
            logger.info(
                "Response generated successfully",
                provider=provider.value,
                model=model_used,
                processing_time=processing_time,
                tokens_used=tokens_used,
                context_docs=len(context_documents or [])
            )
            
            return response
            
        except Exception as e:
            logger.error(
                "Response generation failed",
                provider=provider.value,
                error=str(e),
                message_len=len(request.message)
            )
            raise ModelError(f"Failed to generate response: {str(e)}")
    
    async def generate_streaming_response(
        self,
        request: ChatRequest,
        context_documents: Optional[List[str]] = None
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming response using specified model provider
        
        Args:
            request: Chat request with message and parameters
            context_documents: Optional context documents for RAG
            
        Yields:
            Response chunks as strings
            
        Raises:
            ModelError: If streaming response generation fails
        """
        if not request.stream:
            # Non-streaming fallback
            response = await self.generate_response(request, context_documents)
            yield response.response
            return
        
        provider = request.model_provider or self.default_provider
        
        # Build the full prompt with context
        full_prompt = self._build_prompt_with_context(
            request.message,
            context_documents or [],
            request.template_type
        )
        
        try:
            if provider == ModelProvider.GEMINI:
                async for chunk in self._generate_gemini_streaming_response(
                    full_prompt,
                    request.temperature,
                    request.max_tokens
                ):
                    yield chunk
            elif provider == ModelProvider.OLLAMA:
                async for chunk in self._generate_ollama_streaming_response(
                    full_prompt,
                    request.temperature,
                    request.max_tokens
                ):
                    yield chunk
            else:
                raise ModelError(f"Streaming not supported for provider: {provider}")
                
        except Exception as e:
            logger.error(
                "Streaming response generation failed",
                provider=provider.value,
                error=str(e)
            )
            raise ModelError(f"Failed to generate streaming response: {str(e)}")
    
    async def _generate_gemini_response(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> tuple[str, str, Optional[int]]:
        """Generate response using Gemini"""
        if not self.gemini_client:
            raise ModelError("Gemini client not configured")
        
        try:
            # Configure generation parameters
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.gemini_client.generate_content(
                    prompt,
                    generation_config=generation_config
                )
            )
            
            if not response.text:
                raise ModelError("Gemini returned empty response")
            
            return response.text, "gemini-pro", None  # Gemini doesn't return token count
            
        except Exception as e:
            raise ModelError(f"Gemini generation failed: {str(e)}")
    
    async def _generate_ollama_response(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> tuple[str, str, Optional[int]]:
        """Generate response using Ollama"""
        if not self.ollama_client:
            raise ModelError("Ollama client not configured")
        
        try:
            # Get default model or use configured one
            available_models = await self._get_ollama_models()
            if not available_models:
                raise ModelError("No Ollama models available")
            
            model_name = available_models[0].name  # Use first available model
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.ollama_client.chat(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                    options={
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                )
            )
            
            message = response.get('message', {})
            content = message.get('content', '')
            
            if not content:
                raise ModelError("Ollama returned empty response")
            
            return content, model_name, None  # Token count not available in simple response
            
        except Exception as e:
            raise ModelError(f"Ollama generation failed: {str(e)}")
    
    async def _generate_gemini_streaming_response(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> AsyncGenerator[str, None]:
        """Generate streaming response using Gemini"""
        if not self.gemini_client:
            raise ModelError("Gemini client not configured")
        
        try:
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            
            response_stream = self.gemini_client.generate_content(
                prompt,
                generation_config=generation_config,
                stream=True
            )
            
            for chunk in response_stream:
                if chunk.text:
                    yield chunk.text
                    
        except Exception as e:
            raise ModelError(f"Gemini streaming failed: {str(e)}")
    
    async def _generate_ollama_streaming_response(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int
    ) -> AsyncGenerator[str, None]:
        """Generate streaming response using Ollama"""
        if not self.ollama_client:
            raise ModelError("Ollama client not configured")
        
        try:
            available_models = await self._get_ollama_models()
            if not available_models:
                raise ModelError("No Ollama models available")
            
            model_name = available_models[0].name
            
            stream = self.ollama_client.chat(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                options={
                    "temperature": temperature,
                    "num_predict": max_tokens
                },
                stream=True
            )
            
            for chunk in stream:
                message = chunk.get('message', {})
                content = message.get('content', '')
                if content:
                    yield content
                    
        except Exception as e:
            raise ModelError(f"Ollama streaming failed: {str(e)}")
    
    def _build_prompt_with_context(
        self,
        user_message: str,
        context_documents: List[str],
        template_type: str
    ) -> str:
        """Build prompt with context documents"""
        if not context_documents:
            return user_message
        
        context_section = "\n".join([
            f"Document {i+1}: {doc}" 
            for i, doc in enumerate(context_documents[:5])  # Limit to top 5 documents
        ])
        
        prompt = f"""Context information:
{context_section}

Question: {user_message}

Please answer the question based on the provided context information. If the context doesn't contain relevant information, please say so and provide a general response.

Answer:"""
        
        return prompt
    
    def _format_response(self, response_text: str, format_type: ResponseFormat) -> str:
        """Format response according to requested format"""
        if format_type == ResponseFormat.TEXT:
            return response_text
        elif format_type == ResponseFormat.JSON:
            # Try to extract or format as JSON
            try:
                # If response is already JSON, validate it
                json.loads(response_text)
                return response_text
            except json.JSONDecodeError:
                # Wrap in JSON structure
                return json.dumps({"response": response_text}, ensure_ascii=False, indent=2)
        elif format_type == ResponseFormat.MARKDOWN:
            # Simple markdown formatting
            if not response_text.startswith('#'):
                return f"# Response\n\n{response_text}"
            return response_text
        else:
            return response_text
    
    def _generate_conversation_id(self) -> str:
        """Generate unique conversation ID"""
        import uuid
        return str(uuid.uuid4())
    
    async def health_check(self) -> Dict[str, bool]:
        """Check health of all configured model providers"""
        health_status = {}
        
        # Check Gemini
        if self.gemini_client:
            try:
                # Simple test generation
                test_response = await asyncio.wait_for(
                    self._generate_gemini_response("Hello", 0.1, 10),
                    timeout=10
                )
                health_status["gemini"] = bool(test_response[0])
            except Exception:
                health_status["gemini"] = False
        else:
            health_status["gemini"] = False
        
        # Check Ollama
        if self.ollama_client:
            try:
                models = await asyncio.wait_for(
                    self._get_ollama_models(refresh=True),
                    timeout=10
                )
                health_status["ollama"] = len(models) > 0
            except Exception:
                health_status["ollama"] = False
        else:
            health_status["ollama"] = False
        
        return health_status
