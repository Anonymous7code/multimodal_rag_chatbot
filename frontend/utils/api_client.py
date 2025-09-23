"""
API client for communicating with FastAPI backend
"""
import httpx
import streamlit as st
import json
from typing import Dict, List, Any, Optional, AsyncGenerator
import asyncio
from pathlib import Path


class APIClient:
    """Client for FastAPI backend communication"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.timeout = 30.0
        
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        files: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make HTTP request to API"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            if method.upper() == "GET":
                response = await client.get(url, params=params)
            elif method.upper() == "POST":
                if files:
                    response = await client.post(url, data=data, files=files)
                else:
                    response = await client.post(url, json=data, params=params)
            elif method.upper() == "DELETE":
                response = await client.delete(url, params=params)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check API health"""
        try:
            return await self._make_request("GET", "/api/v1/health/")
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
    
    async def detailed_health_check(self) -> Dict[str, Any]:
        """Get detailed health information"""
        try:
            return await self._make_request("GET", "/api/v1/health/detailed")
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        model_provider: Optional[str] = None,
        template_type: str = "default",
        temperature: float = 0.7,
        max_tokens: int = 4000,
        include_context: bool = True,
        context_limit: int = 5
    ) -> Dict[str, Any]:
        """Send chat message"""
        data = {
            "message": message,
            "conversation_id": conversation_id,
            "model_provider": model_provider,
            "template_type": template_type,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "include_context": include_context,
            "context_limit": context_limit,
            "response_format": "text",
            "stream": False
        }
        
        return await self._make_request("POST", "/api/v1/chat/", data=data)
    
    async def upload_document(
        self,
        file_path: Path,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Upload document"""
        files = {"file": (file_path.name, open(file_path, "rb"))}
        data = {}
        
        if description:
            data["description"] = description
        if tags:
            data["tags"] = json.dumps(tags)
        
        try:
            return await self._make_request("POST", "/api/v1/documents/upload", data=data, files=files)
        finally:
            files["file"][1].close()
    
    async def upload_document_bytes(
        self,
        file_content: bytes,
        filename: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Upload document from bytes"""
        files = {"file": (filename, file_content)}
        data = {}
        
        if description:
            data["description"] = description
        if tags:
            data["tags"] = json.dumps(tags)
        
        return await self._make_request("POST", "/api/v1/documents/upload", data=data, files=files)
    
    async def list_documents(
        self, 
        page: int = 1, 
        page_size: int = 10,
        status_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """List documents"""
        params = {"page": page, "page_size": page_size}
        if status_filter:
            params["status_filter"] = status_filter
            
        return await self._make_request("GET", "/api/v1/documents/", params=params)
    
    async def delete_document(self, document_id: str) -> Dict[str, Any]:
        """Delete document"""
        return await self._make_request("DELETE", f"/api/v1/documents/{document_id}")
    
    async def search_documents(
        self,
        query: str,
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """Search documents"""
        data = {
            "query": query,
            "top_k": top_k,
            "similarity_threshold": similarity_threshold
        }
        
        return await self._make_request("POST", "/api/v1/documents/search", data=data)
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        return await self._make_request("GET", "/api/v1/documents/stats")
    
    async def get_supported_formats(self) -> Dict[str, Any]:
        """Get supported file formats"""
        return await self._make_request("GET", "/api/v1/documents/supported-formats")
    
    async def get_available_models(self) -> Dict[str, Any]:
        """Get available models"""
        return await self._make_request("GET", "/api/v1/chat/models")
    
    async def get_available_templates(self) -> Dict[str, Any]:
        """Get available templates"""
        return await self._make_request("GET", "/api/v1/chat/templates")


# Synchronous wrapper for Streamlit
class SyncAPIClient:
    """Synchronous wrapper for APIClient"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.client = APIClient(base_url)
    
    def _run_async(self, coro):
        """Run async function in sync context"""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(coro)
    
    def health_check(self) -> Dict[str, Any]:
        return self._run_async(self.client.health_check())
    
    def detailed_health_check(self) -> Dict[str, Any]:
        return self._run_async(self.client.detailed_health_check())
    
    def chat(self, **kwargs) -> Dict[str, Any]:
        return self._run_async(self.client.chat(**kwargs))
    
    def upload_document_bytes(self, **kwargs) -> Dict[str, Any]:
        return self._run_async(self.client.upload_document_bytes(**kwargs))
    
    def list_documents(self, **kwargs) -> Dict[str, Any]:
        return self._run_async(self.client.list_documents(**kwargs))
    
    def delete_document(self, document_id: str) -> Dict[str, Any]:
        return self._run_async(self.client.delete_document(document_id))
    
    def search_documents(self, **kwargs) -> Dict[str, Any]:
        return self._run_async(self.client.search_documents(**kwargs))
    
    def get_collection_stats(self) -> Dict[str, Any]:
        return self._run_async(self.client.get_collection_stats())
    
    def get_supported_formats(self) -> Dict[str, Any]:
        return self._run_async(self.client.get_supported_formats())
    
    def get_available_models(self) -> Dict[str, Any]:
        return self._run_async(self.client.get_available_models())
    
    def get_available_templates(self) -> Dict[str, Any]:
        return self._run_async(self.client.get_available_templates())
