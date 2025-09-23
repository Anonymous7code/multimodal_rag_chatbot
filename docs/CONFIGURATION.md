# Configuration Guide

Comprehensive configuration guide for the Multimodal RAG Chatbot system.

## Configuration Overview

The system uses a hierarchical configuration approach:
1. **Environment Variables** (highest priority)
2. **Configuration Files**
3. **Default Values** (lowest priority)

## Environment Variables

### Core Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `ENVIRONMENT` | Deployment environment | `development` | No |
| `DEBUG` | Enable debug mode | `True` | No |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `LOG_FORMAT` | Log format (json/text) | `json` | No |

### API Keys

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GEMINI_API_KEY` | Google Gemini API key | None | Yes* |
| `OPENAI_API_KEY` | OpenAI API key | None | No |
| `SECRET_KEY` | JWT secret key | `default` | Yes |

*Required for Gemini provider

### Model Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MODEL_PROVIDER` | Default LLM provider | `gemini` | No |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` | No |
| `OLLAMA_MODEL` | Default Ollama model | `llama3.1:latest` | No |
| `DEFAULT_EMBEDDING_MODEL` | Default embedding model | `all-MiniLM-L6-v2` | No |
| `TEMPERATURE` | Default temperature | `0.7` | No |
| `MAX_TOKENS` | Default max tokens | `4000` | No |

### Database Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `CHROMA_DB_PATH` | ChromaDB storage path | `./data/chroma_db` | No |
| `CHROMA_COLLECTION_NAME` | Collection name | `multimodal_rag` | No |
| `SIMILARITY_TOP_K` | Default top-k results | `5` | No |
| `SIMILARITY_THRESHOLD` | Default similarity threshold | `0.7` | No |

### Document Processing

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MAX_FILE_SIZE_MB` | Maximum file size | `50` | No |
| `SUPPORTED_FORMATS` | Supported file formats | See below | No |
| `CHUNK_SIZE` | Text chunk size | `1000` | No |
| `CHUNK_OVERLAP` | Chunk overlap | `200` | No |

### Performance & Security

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MAX_CONCURRENT_REQUESTS` | Max concurrent requests | `10` | No |
| `REQUEST_TIMEOUT` | Request timeout (seconds) | `300` | No |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` | No |
| `CACHE_TTL` | Cache TTL (seconds) | `3600` | No |
| `ALLOWED_ORIGINS` | CORS allowed origins | See below | No |

### UI Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DEFAULT_TEMPLATE` | Default prompt template | `default` | No |
| `ENABLE_CHAT_HISTORY` | Enable chat history | `true` | No |
| `MAX_CHAT_HISTORY` | Max chat messages | `100` | No |

## Configuration Files

### Environment File (.env)

Create `backend/.env`:
```env
# =============================================================================
# MULTIMODAL RAG CHATBOT CONFIGURATION
# =============================================================================

# Environment
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
LOG_FORMAT=json

# =============================================================================
# API KEYS (REQUIRED)
# =============================================================================

# Google Gemini API Key (Get from: https://ai.google.dev/)
GEMINI_API_KEY=your_gemini_api_key_here

# OpenAI API Key (Optional - for OpenAI embeddings/models)
OPENAI_API_KEY=your_openai_api_key_here

# Security
SECRET_KEY=your_super_secret_key_change_in_production_minimum_32_chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# =============================================================================
# MODEL CONFIGURATION
# =============================================================================

# Default LLM Provider: gemini, ollama
MODEL_PROVIDER=gemini

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:latest

# Default Settings
DEFAULT_EMBEDDING_MODEL=all-MiniLM-L6-v2
TEMPERATURE=0.7
MAX_TOKENS=4000

# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================

# ChromaDB Settings
CHROMA_DB_PATH=./data/chroma_db
CHROMA_COLLECTION_NAME=multimodal_rag

# Search Settings
SIMILARITY_TOP_K=5
SIMILARITY_THRESHOLD=0.7

# =============================================================================
# DOCUMENT PROCESSING
# =============================================================================

# File Handling
MAX_FILE_SIZE_MB=50
SUPPORTED_FORMATS=pdf,docx,txt,xlsx,csv,jpg,jpeg,png,gif,bmp

# Text Processing
CHUNK_SIZE=1000
CHUNK_OVERLAP=200

# =============================================================================
# PERFORMANCE & CACHING
# =============================================================================

# Concurrency
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=300

# Redis Caching
REDIS_URL=redis://localhost:6379/0
CACHE_TTL=3600

# =============================================================================
# SECURITY & CORS
# =============================================================================

# CORS Configuration
ALLOWED_ORIGINS=["http://localhost:3000", "http://localhost:8501", "https://yourdomain.com"]

# =============================================================================
# UI CONFIGURATION
# =============================================================================

# Templates
DEFAULT_TEMPLATE=default
ENABLE_CHAT_HISTORY=true
MAX_CHAT_HISTORY=100

# =============================================================================
# LOGGING & MONITORING
# =============================================================================

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Monitoring
ENABLE_METRICS=true
METRICS_PORT=9090
```

### Template Configuration

#### Default Template (`config/templates/default.json`)
```json
{
  "name": "Default Assistant",
  "description": "General purpose conversational assistant",
  "system_prompt": "You are a helpful, harmless, and honest AI assistant. Provide accurate, well-structured responses based on the given context and user questions.",
  "user_prompt_template": "Context: {context}\\n\\nUser Question: {user_message}\\n\\nPlease provide a comprehensive answer based on the context provided.",
  "parameters": {
    "temperature": 0.7,
    "max_tokens": 4000,
    "top_p": 0.9,
    "presence_penalty": 0.0,
    "frequency_penalty": 0.0
  },
  "metadata": {
    "category": "general",
    "use_cases": ["Q&A", "general assistance", "information retrieval"],
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Creative Template (`config/templates/creative.json`)
```json
{
  "name": "Creative Assistant",
  "description": "Creative writing and brainstorming assistant",
  "system_prompt": "You are a creative writing assistant with expertise in storytelling, ideation, and artistic expression. Help users with creative projects while maintaining originality and inspiration.",
  "user_prompt_template": "Context for inspiration: {context}\\n\\nCreative request: {user_message}\\n\\nPlease provide creative, original, and inspiring content that addresses this request.",
  "parameters": {
    "temperature": 0.9,
    "max_tokens": 4000,
    "top_p": 0.95,
    "presence_penalty": 0.3,
    "frequency_penalty": 0.2
  },
  "metadata": {
    "category": "creative",
    "use_cases": ["creative writing", "brainstorming", "artistic projects"],
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Analytical Template (`config/templates/analytical.json`)
```json
{
  "name": "Analytical Assistant",
  "description": "Data analysis and research-focused assistant",
  "system_prompt": "You are an analytical assistant specializing in data interpretation, research analysis, and logical reasoning. Provide structured, evidence-based responses with clear reasoning.",
  "user_prompt_template": "Research context: {context}\\n\\nAnalytical question: {user_message}\\n\\nPlease provide a structured analysis with evidence-based insights, clear reasoning, and actionable conclusions.",
  "parameters": {
    "temperature": 0.3,
    "max_tokens": 4000,
    "top_p": 0.8,
    "presence_penalty": 0.0,
    "frequency_penalty": 0.0
  },
  "metadata": {
    "category": "analytical",
    "use_cases": ["data analysis", "research", "logical reasoning"],
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Technical Template (`config/templates/technical.json`)
```json
{
  "name": "Technical Assistant",
  "description": "Programming and technical documentation assistant",
  "system_prompt": "You are a technical assistant with expertise in software development, system architecture, and technical documentation. Provide precise, well-structured technical guidance with code examples when appropriate.",
  "user_prompt_template": "Technical context: {context}\\n\\nTechnical question: {user_message}\\n\\nPlease provide detailed technical guidance with code examples, best practices, and implementation details where relevant.",
  "parameters": {
    "temperature": 0.2,
    "max_tokens": 4000,
    "top_p": 0.8,
    "presence_penalty": 0.0,
    "frequency_penalty": 0.0
  },
  "metadata": {
    "category": "technical",
    "use_cases": ["programming", "system design", "technical documentation"],
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

### Embedding Models Configuration

#### Embedding Models (`config/embeddings/embedding_models.json`)
```json
{
  "models": [
    {
      "name": "all-MiniLM-L6-v2",
      "type": "sentence_transformer",
      "dimensions": 384,
      "description": "Lightweight and fast, good for general purposes",
      "max_seq_length": 256,
      "model_size_mb": 80,
      "recommended_use_cases": ["general embedding", "similarity search", "clustering"],
      "performance": {
        "speed": "fast",
        "memory_usage": "low",
        "accuracy": "good"
      }
    },
    {
      "name": "all-mpnet-base-v2",
      "type": "sentence_transformer",
      "dimensions": 768,
      "description": "High quality embeddings with better semantic understanding",
      "max_seq_length": 384,
      "model_size_mb": 420,
      "recommended_use_cases": ["high-quality semantic search", "document similarity", "RAG applications"],
      "performance": {
        "speed": "medium",
        "memory_usage": "medium",
        "accuracy": "high"
      }
    }
  ],
  "recommendations": {
    "for_development": "all-MiniLM-L6-v2",
    "for_production_balanced": "all-mpnet-base-v2",
    "for_production_fast": "all-MiniLM-L6-v2",
    "for_production_accuracy": "text-embedding-3-large",
    "for_multilingual": "text-embedding-3-small",
    "for_cost_sensitive": "all-MiniLM-L6-v2"
  },
  "configuration_guide": {
    "chunk_size_recommendations": {
      "all-MiniLM-L6-v2": 200,
      "all-mpnet-base-v2": 300,
      "text-embedding-ada-002": 500
    },
    "batch_size_recommendations": {
      "all-MiniLM-L6-v2": 64,
      "all-mpnet-base-v2": 32,
      "text-embedding-ada-002": 100
    }
  }
}
```

## Model Provider Configuration

### Google Gemini

#### Setup
1. Visit [Google AI Studio](https://ai.google.dev/)
2. Create API key
3. Set `GEMINI_API_KEY` environment variable

#### Configuration Options
```env
# Gemini-specific settings
GEMINI_API_KEY=your_key_here
MODEL_PROVIDER=gemini

# Available models: gemini-pro, gemini-pro-vision, gemini-2.0-flash
```

#### Features
- **Context Length**: Up to 32,768 tokens
- **Streaming**: Supported
- **Multimodal**: Supported (vision models)
- **Rate Limits**: 60 requests/minute (free tier)

### Ollama

#### Setup
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull models
ollama pull llama3.1
ollama pull mistral
ollama pull codellama
```

#### Configuration Options
```env
# Ollama settings
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:latest
MODEL_PROVIDER=ollama
```

#### Popular Models
- **llama3.1:latest** - Meta's Llama 3.1 (8B, 70B, 405B)
- **mistral:latest** - Mistral 7B
- **codellama:latest** - Code generation specialist
- **phi3:latest** - Microsoft's Phi-3 (3.8B)

### OpenAI (Future Support)

#### Configuration Options
```env
# OpenAI settings (planned)
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4
MODEL_PROVIDER=openai
```

## Embedding Configuration

### Model Selection Guidelines

| Use Case | Recommended Model | Reason |
|----------|------------------|---------|
| Development/Testing | all-MiniLM-L6-v2 | Fast, lightweight |
| Production (Balanced) | all-mpnet-base-v2 | Good quality/speed balance |
| Production (Accuracy) | text-embedding-3-large | Highest quality |
| Multilingual | text-embedding-3-small | Best multilingual support |
| Cost-Sensitive | all-MiniLM-L6-v2 | Free, local processing |

### Performance Tuning

#### Chunk Size Optimization
```python
# Document type specific recommendations
CHUNK_SIZES = {
    "technical_docs": 800,    # Code and technical content
    "research_papers": 1200,  # Academic content
    "general_docs": 1000,     # Default
    "chat_logs": 500,         # Conversational content
    "legal_docs": 1500        # Dense, formal content
}
```

#### Batch Processing
```python
# Batch size by model and hardware
BATCH_SIZES = {
    "all-MiniLM-L6-v2": {
        "cpu": 32,
        "gpu": 128
    },
    "all-mpnet-base-v2": {
        "cpu": 16,
        "gpu": 64
    }
}
```

## Database Configuration

### ChromaDB Settings

#### Basic Configuration
```python
# In app/core/config.py
class DatabaseConfig(BaseModel):
    chroma_db_path: str = "./data/chroma_db"
    collection_name: str = "multimodal_rag"
    similarity_top_k: int = 5
    similarity_threshold: float = 0.7
```

#### Advanced Configuration
```env
# ChromaDB advanced settings
CHROMA_DB_PATH=/app/data/chroma_db
CHROMA_COLLECTION_NAME=multimodal_rag
CHROMA_PERSIST_DIRECTORY=/app/data/chroma_db
CHROMA_ANONYMIZED_TELEMETRY=false

# Search optimization
SIMILARITY_TOP_K=5
SIMILARITY_THRESHOLD=0.7
MAX_SEARCH_RESULTS=20
SEARCH_TIMEOUT_SECONDS=30
```

#### Collection Management
```python
# Collection settings in ChromaDB
collection_metadata = {
    "description": "Multimodal RAG collection",
    "embedding_model": "all-MiniLM-L6-v2",
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "created_at": "2024-01-01T00:00:00Z"
}
```

### Redis Configuration (Caching)

#### Basic Setup
```env
# Redis settings
REDIS_URL=redis://localhost:6379/0
REDIS_PASSWORD=your_redis_password
REDIS_DB=0
CACHE_TTL=3600
```

#### Advanced Redis Configuration
```env
# Redis advanced settings
REDIS_MAX_CONNECTIONS=100
REDIS_SOCKET_TIMEOUT=30
REDIS_SOCKET_CONNECT_TIMEOUT=30
REDIS_RETRY_ON_TIMEOUT=true
REDIS_HEALTH_CHECK_INTERVAL=30
```

## Performance Configuration

### Concurrency Settings

```env
# Request handling
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=300
WORKER_PROCESSES=4

# Async settings
ASYNC_POOL_SIZE=100
ASYNC_TIMEOUT=30
```

### Memory Management

```env
# Memory limits (in MB)
MAX_MEMORY_USAGE=4096
EMBEDDING_CACHE_SIZE=1000
MODEL_CACHE_SIZE=2

# Garbage collection
ENABLE_GC_OPTIMIZATION=true
GC_THRESHOLD=1000
```

### Hardware Optimization

#### CPU Optimization
```env
# CPU settings
MAX_CPU_CORES=4
EMBEDDING_THREADS=2
PROCESSING_THREADS=4
```

#### GPU Optimization (for local models)
```env
# GPU settings
CUDA_VISIBLE_DEVICES=0
GPU_MEMORY_FRACTION=0.8
ENABLE_GPU_ACCELERATION=true
```

## Security Configuration

### Authentication Settings

```env
# JWT Configuration
SECRET_KEY=your_super_secret_key_minimum_32_characters
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# API Keys
REQUIRE_API_KEY=false  # Set to true for production
API_KEY_HEADER=X-API-Key
```

### CORS Configuration

```env
# CORS settings
ALLOWED_ORIGINS=["http://localhost:3000", "http://localhost:8501", "https://yourdomain.com"]
ALLOWED_METHODS=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
ALLOWED_HEADERS=["*"]
ALLOW_CREDENTIALS=true
```

### Input Validation

```env
# Validation settings
MAX_MESSAGE_LENGTH=10000
MAX_FILENAME_LENGTH=255
ALLOWED_FILE_TYPES=pdf,docx,txt,xlsx,csv,jpg,jpeg,png,gif,bmp
SCAN_UPLOADS_FOR_MALWARE=false
```

## Logging Configuration

### Basic Logging
```env
# Logging settings
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/app/logs/app.log
LOG_ROTATION=daily
LOG_RETENTION=30
```

### Advanced Logging
```env
# Structured logging
ENABLE_REQUEST_LOGGING=true
ENABLE_PERFORMANCE_LOGGING=true
ENABLE_ERROR_TRACKING=true

# External logging
SENTRY_DSN=your_sentry_dsn
ELASTICSEARCH_URL=http://localhost:9200
LOGSTASH_HOST=localhost
LOGSTASH_PORT=5000
```

### Log Levels by Component
```python
COMPONENT_LOG_LEVELS = {
    "rag_service": "INFO",
    "embedding_service": "WARNING",
    "model_service": "INFO",
    "document_processor": "INFO",
    "api": "INFO",
    "database": "WARNING"
}
```

## Monitoring Configuration

### Health Check Settings
```env
# Health checks
HEALTH_CHECK_INTERVAL=30
HEALTH_CHECK_TIMEOUT=10
ENABLE_DETAILED_HEALTH_CHECKS=true

# Service monitoring
MONITOR_DISK_USAGE=true
MONITOR_MEMORY_USAGE=true
MONITOR_CPU_USAGE=true
MONITOR_RESPONSE_TIMES=true
```

### Metrics Collection
```env
# Prometheus metrics
ENABLE_METRICS=true
METRICS_PORT=9090
METRICS_PATH=/metrics

# Custom metrics
TRACK_DOCUMENT_PROCESSING_TIME=true
TRACK_EMBEDDING_GENERATION_TIME=true
TRACK_MODEL_INFERENCE_TIME=true
TRACK_SEARCH_PERFORMANCE=true
```

## Environment-Specific Configurations

### Development
```env
# Development settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
RELOAD_ON_CHANGE=true

# Relaxed security
REQUIRE_HTTPS=false
CORS_ALLOW_ALL_ORIGINS=true
DISABLE_RATE_LIMITING=true
```

### Testing
```env
# Testing settings
ENVIRONMENT=testing
DEBUG=false
LOG_LEVEL=WARNING

# Test database
CHROMA_DB_PATH=./test_data/chroma_db
USE_IN_MEMORY_DB=true
RESET_DB_ON_STARTUP=true
```

### Production
```env
# Production settings
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Security hardening
REQUIRE_HTTPS=true
ENABLE_RATE_LIMITING=true
VALIDATE_API_KEYS=true
SECURE_HEADERS=true

# Performance optimization
PRELOAD_MODELS=true
ENABLE_CACHING=true
OPTIMIZE_FOR_MEMORY=true
```

## Configuration Validation

### Validation Script
```python
#!/usr/bin/env python
"""Configuration validation script"""

import os
import sys
from pathlib import Path

def validate_config():
    """Validate configuration"""
    errors = []
    
    # Check required API keys
    if not os.getenv("GEMINI_API_KEY") and os.getenv("MODEL_PROVIDER") == "gemini":
        errors.append("GEMINI_API_KEY is required when using Gemini provider")
    
    # Check database path
    db_path = Path(os.getenv("CHROMA_DB_PATH", "./data/chroma_db"))
    if not db_path.parent.exists():
        errors.append(f"Database parent directory does not exist: {db_path.parent}")
    
    # Check file size limits
    max_size = int(os.getenv("MAX_FILE_SIZE_MB", 50))
    if max_size > 500:
        errors.append("MAX_FILE_SIZE_MB should not exceed 500MB")
    
    # Check chunk settings
    chunk_size = int(os.getenv("CHUNK_SIZE", 1000))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", 200))
    if chunk_overlap >= chunk_size:
        errors.append("CHUNK_OVERLAP must be less than CHUNK_SIZE")
    
    if errors:
        print("Configuration errors found:")
        for error in errors:
            print(f"  ❌ {error}")
        sys.exit(1)
    else:
        print("✅ Configuration validation passed")

if __name__ == "__main__":
    validate_config()
```

## Configuration Best Practices

### Security Best Practices
1. **Never commit API keys** to version control
2. **Use environment variables** for sensitive data
3. **Rotate secrets regularly**
4. **Use strong, unique passwords**
5. **Enable HTTPS** in production
6. **Validate all inputs**
7. **Implement rate limiting**
8. **Monitor for suspicious activity**

### Performance Best Practices
1. **Choose appropriate model sizes** for your hardware
2. **Optimize chunk sizes** for your document types
3. **Use caching** for frequently accessed data
4. **Monitor resource usage**
5. **Implement connection pooling**
6. **Use batch processing** when possible
7. **Scale horizontally** when needed

### Maintenance Best Practices
1. **Document configuration changes**
2. **Version control** configuration files
3. **Test configurations** before deployment
4. **Monitor configuration drift**
5. **Automate configuration validation**
6. **Back up configurations**
7. **Use configuration management tools**

## Troubleshooting Configuration Issues

### Common Problems

#### "API Key Not Found"
```bash
# Check if environment variable is set
echo $GEMINI_API_KEY

# Verify in application
python -c "import os; print(os.getenv('GEMINI_API_KEY', 'NOT_SET'))"
```

#### "Database Connection Failed"
```bash
# Check ChromaDB path
ls -la ./data/chroma_db

# Test ChromaDB
python -c "import chromadb; print('ChromaDB OK')"
```

#### "Model Loading Failed"
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check model availability
ollama list
```

#### "High Memory Usage"
```bash
# Check memory usage
docker stats

# Optimize settings
export EMBEDDING_CACHE_SIZE=500
export MAX_CONCURRENT_REQUESTS=5
```

### Configuration Testing

```python
# Test configuration script
import os
from app.core.config import Settings

def test_config():
    """Test configuration loading"""
    settings = Settings()
    
    print(f"Environment: {settings.environment}")
    print(f"Model Provider: {settings.models.provider}")
    print(f"Database Path: {settings.database.chroma_db_path}")
    print(f"Log Level: {settings.logging.level}")
    
    # Test API keys
    if settings.models.gemini_api_key:
        print("✅ Gemini API key configured")
    else:
        print("❌ Gemini API key missing")

if __name__ == "__main__":
    test_config()
```

## Migration Guides

### Upgrading from v0.x to v1.0
1. **Backup your data** and configuration
2. **Update environment variables** using new naming
3. **Migrate database** if schema changed
4. **Test configuration** before full deployment
5. **Update monitoring** and logging setup

### Database Migration
```python
# Migration script example
def migrate_database():
    """Migrate database to new version"""
    # Backup current database
    # Apply schema changes
    # Migrate data
    # Verify migration
    pass
```

This configuration guide should help you optimize your Multimodal RAG Chatbot deployment for your specific needs and environment.