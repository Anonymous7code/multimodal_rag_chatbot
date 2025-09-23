# API Guide

Complete guide to the Multimodal RAG Chatbot API endpoints.

## Base URL

- **Development**: `http://localhost:8000`
- **Production**: `https://your-domain.com`

## Authentication

The API supports multiple authentication methods:

```bash
# API Key (recommended for production)
curl -H "Authorization: Bearer your_api_key" http://localhost:8000/api/v1/health/

# No authentication (development only)
curl http://localhost:8000/api/v1/health/
```

## Endpoints

### Health Check

#### GET /api/v1/health/
Basic health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "services": {
    "api": true
  }
}
```

#### GET /api/v1/health/detailed
Detailed health check with service status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "services": {
    "vector_store": true,
    "embedding_service": true,
    "gemini": true,
    "ollama": false
  },
  "statistics": {
    "total_documents": 25,
    "completed_documents": 23,
    "failed_documents": 2,
    "total_chunks": 1250,
    "vector_count": 1250
  }
}
```

### Chat Endpoints

#### POST /api/v1/chat/
Generate response using RAG pipeline.

**Request Body:**
```json
{
  "message": "What is machine learning?",
  "conversation_id": "optional-uuid",
  "model_provider": "gemini",
  "template_type": "default",
  "temperature": 0.7,
  "max_tokens": 4000,
  "include_context": true,
  "context_limit": 5,
  "response_format": "text",
  "stream": false
}
```

**Response:**
```json
{
  "response": "Machine learning is a subset of artificial intelligence...",
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "model_used": "gemini-pro",
  "template_used": "default",
  "processing_time": 2.34,
  "tokens_used": 156,
  "context_documents": [
    "Machine learning involves algorithms that can learn...",
    "There are three main types of machine learning..."
  ],
  "sources": [
    {
      "document_id": "doc123",
      "chunk_id": "chunk456",
      "similarity_score": 0.92,
      "content_preview": "Machine learning is a method of data analysis..."
    }
  ],
  "metadata": {
    "provider": "gemini",
    "temperature": 0.7,
    "context_length": 1024
  }
}
```

#### POST /api/v1/chat/stream
Generate streaming response using Server-Sent Events.

**Request Body:** Same as `/api/v1/chat/` with `"stream": true`

**Response (SSE):**
```
data: {"content": "Machine", "type": "content"}

data: {"content": " learning", "type": "content"}

data: {"content": " is", "type": "content"}

data: {"type": "completion", "conversation_id": "uuid", "context_docs_count": 3}
```

#### GET /api/v1/chat/models
Get available models for chat.

**Response:**
```json
{
  "models": [
    {
      "name": "gemini-pro",
      "provider": "gemini",
      "description": "Gemini Pro - Text generation model",
      "context_length": 32768,
      "supports_streaming": true,
      "supports_multimodal": false,
      "available": true
    }
  ],
  "default_model": "gemini-pro"
}
```

#### GET /api/v1/chat/templates
Get available prompt templates.

**Response:**
```json
{
  "templates": [
    {
      "type": "default",
      "name": "Default Assistant",
      "description": "General purpose conversational assistant",
      "category": "general",
      "use_cases": ["Q&A", "general assistance"],
      "parameters": {
        "temperature": 0.7,
        "max_tokens": 4000
      }
    }
  ]
}
```

### Document Endpoints

#### POST /api/v1/documents/upload
Upload and process a document.

**Request (multipart/form-data):**
```
file: document.pdf
description: "Research paper on AI"
tags: ["research", "AI", "machine learning"]
```

**Response:**
```json
{
  "document_id": "20241201_a1b2c3d4_document.pdf",
  "filename": "document.pdf",
  "status": "completed",
  "message": "Successfully processed 15 chunks",
  "upload_timestamp": "2024-01-01T12:00:00Z"
}
```

#### GET /api/v1/documents/
List uploaded documents with pagination.

**Parameters:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 10)
- `status_filter`: Filter by status (optional)

**Response:**
```json
{
  "documents": [
    {
      "id": "20241201_a1b2c3d4_document.pdf",
      "filename": "document.pdf",
      "document_type": "pdf",
      "size": 1048576,
      "upload_timestamp": "2024-01-01T12:00:00Z",
      "processing_status": "completed",
      "chunk_count": 15,
      "description": "Research paper on AI",
      "tags": ["research", "AI"],
      "metadata": {
        "pages": 10,
        "pdf_metadata": {
          "title": "AI Research Paper"
        }
      }
    }
  ],
  "total_count": 25,
  "page": 1,
  "page_size": 10
}
```

#### DELETE /api/v1/documents/{document_id}
Delete a document and its embeddings.

**Response:**
```json
{
  "message": "Document deleted successfully",
  "data": {
    "document_id": "20241201_a1b2c3d4_document.pdf"
  },
  "timestamp": "2024-01-01T12:00:00Z"
}
```

#### POST /api/v1/documents/search
Search for similar documents.

**Request Body:**
```json
{
  "query": "machine learning algorithms",
  "top_k": 5,
  "similarity_threshold": 0.7,
  "filter_metadata": {
    "document_type": "pdf"
  }
}
```

**Response:**
```json
{
  "results": [
    {
      "content": "Machine learning algorithms are computational methods...",
      "metadata": {
        "document_id": "doc123",
        "chunk_index": 2,
        "filename": "ml_guide.pdf"
      },
      "similarity_score": 0.92,
      "document_id": "doc123",
      "chunk_id": "chunk456"
    }
  ],
  "query": "machine learning algorithms",
  "total_results": 3,
  "processing_time": 0.15
}
```

#### GET /api/v1/documents/stats
Get collection statistics.

**Response:**
```json
{
  "total_documents": 25,
  "completed_documents": 23,
  "failed_documents": 2,
  "total_chunks": 1250,
  "vector_count": 1250,
  "embedding_model": "all-MiniLM-L6-v2",
  "collection_name": "multimodal_rag",
  "document_type_distribution": {
    "pdf": 15,
    "docx": 8,
    "txt": 2
  },
  "similarity_threshold": 0.7,
  "top_k_results": 5
}
```

#### GET /api/v1/documents/supported-formats
Get supported file formats.

**Response:**
```json
{
  "supported_formats": ["pdf", "docx", "txt", "xlsx", "csv", "jpg", "png"],
  "max_file_size_mb": 50,
  "description": "Supported file formats for document upload"
}
```

## Error Handling

### Error Response Format
```json
{
  "error": "Error Type",
  "message": "Human readable error message",
  "details": {
    "field": "Additional error details"
  },
  "timestamp": 1704067200.0,
  "request_id": "req_123456"
}
```

### HTTP Status Codes
- `200`: Success
- `400`: Bad Request (validation error)
- `401`: Unauthorized (authentication required)
- `404`: Not Found
- `413`: Request Entity Too Large (file too big)
- `422`: Unprocessable Entity (validation error)
- `500`: Internal Server Error
- `502`: Bad Gateway (external service error)

### Common Error Types
- `ValidationError`: Invalid input data
- `DocumentProcessingError`: Document processing failed
- `ModelError`: LLM service error
- `VectorStoreError`: Database operation failed
- `AuthenticationError`: Authentication failed
- `RateLimitError`: Too many requests

## Rate Limiting

The API implements rate limiting to ensure fair usage:

- **Anonymous users**: 100 requests/hour
- **Authenticated users**: 1000 requests/hour
- **Document uploads**: 10 files/hour

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1704067200
```

## Request/Response Examples

### Python
```python
import requests
import json

# Chat example
response = requests.post('http://localhost:8000/api/v1/chat/', 
    headers={'Content-Type': 'application/json'},
    json={
        'message': 'What is RAG?',
        'model_provider': 'gemini',
        'include_context': True
    }
)

result = response.json()
print(result['response'])
```

### JavaScript
```javascript
// Chat example
const response = await fetch('http://localhost:8000/api/v1/chat/', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        message: 'What is RAG?',
        model_provider: 'gemini',
        include_context: true
    })
});

const result = await response.json();
console.log(result.response);
```

### cURL
```bash
# Chat example
curl -X POST http://localhost:8000/api/v1/chat/ \\
  -H "Content-Type: application/json" \\
  -d '{
    "message": "What is RAG?",
    "model_provider": "gemini",
    "include_context": true
  }'

# File upload
curl -X POST http://localhost:8000/api/v1/documents/upload \\
  -F "file=@document.pdf" \\
  -F "description=Research paper" \\
  -F "tags=research,AI"
```

## SDK Examples

### Python SDK (hypothetical)
```python
from rag_client import RAGClient

client = RAGClient(base_url="http://localhost:8000")

# Upload document
doc_id = client.upload_document(
    file_path="document.pdf",
    description="Research paper",
    tags=["research", "AI"]
)

# Chat
response = client.chat(
    message="Summarize the main findings",
    include_context=True
)

print(response.text)
```

## WebSocket Support (Future)

Real-time features planned for future versions:
- Live document processing status
- Real-time chat notifications
- Collaborative document annotation

## API Versioning

The API uses URL-based versioning:
- Current: `/api/v1/`
- Future: `/api/v2/`

Breaking changes will increment the major version number.

## OpenAPI Specification

Complete OpenAPI/Swagger documentation is available at:
- **Interactive docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Performance Guidelines

### Best Practices
- Use batch endpoints when possible
- Implement client-side caching
- Use appropriate chunk sizes
- Monitor response times
- Implement proper error handling

### Optimization Tips
- Enable gzip compression
- Use connection pooling
- Implement request queuing
- Cache frequent queries
- Use async/await patterns