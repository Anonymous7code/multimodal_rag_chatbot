# Multimodal RAG Chatbot

A production-grade multimodal RAG (Retrieval-Augmented Generation) chatbot system that supports multiple document types, embedding models, and LLM providers.

## 🚀 Features

### Document Processing
- **Multi-format Support**: PDF, DOCX, TXT, XLSX, CSV, and image files
- **Intelligent Text Extraction**: Advanced text extraction with OCR capabilities
- **Smart Chunking**: Overlap-based text chunking for better context preservation
- **Metadata Extraction**: Automatic metadata extraction and tagging

### Embedding & Search
- **Multiple Embedding Models**: SentenceTransformers, OpenAI embeddings
- **Efficient Vector Storage**: ChromaDB for fast similarity search
- **Configurable Similarity**: Adjustable similarity thresholds
- **Batch Processing**: Optimized batch embedding generation

### LLM Integration
- **Multiple Providers**: Google Gemini, Ollama, OpenAI (expandable)
- **Streaming Responses**: Real-time response streaming
- **Template System**: Customizable prompt templates
- **Context Management**: Intelligent context window management

### User Interface
- **Modern Web UI**: Streamlit-based interactive interface
- **Chat Interface**: Real-time chat with document context
- **Document Management**: Upload, search, and manage documents
- **System Monitoring**: Health checks and performance metrics

### Production Ready
- **FastAPI Backend**: High-performance async API
- **Docker Support**: Complete containerization
- **Logging & Monitoring**: Structured logging and error tracking
- **Configuration Management**: Environment-based configuration
- **Security**: Authentication and input validation

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit     │────│   FastAPI       │────│   ChromaDB      │
│   Frontend      │    │   Backend       │    │   Vector Store  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   LLM Services  │    │   Embedding     │
                    │ (Gemini/Ollama) │    │   Services      │
                    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-repo/multimodal-rag-chatbot.git
   cd multimodal-rag-chatbot
   ```

2. **Environment Setup**
   ```bash
   # Copy environment template
   cp backend/.env.example backend/.env
   
   # Edit configuration
   nano backend/.env
   ```

3. **Add API Keys**
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here  # Optional
   ```

4. **Start with Docker Compose**
   ```bash
   docker-compose up -d
   ```

5. **Access the Application**
   - Frontend: http://localhost:8501
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Manual Installation

1. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # Windows: venv\\Scripts\\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Frontend Setup**
   ```bash
   cd frontend
   pip install -r ../requirements.txt
   streamlit run streamlit_app.py
   ```

3. **Ollama Setup (Optional)**
   ```bash
   # Install Ollama
   curl -fsSL https://ollama.ai/install.sh | sh
   
   # Pull models
   ollama pull llama3.1
   ollama pull mistral
   ```

## 📚 Usage

### 1. Upload Documents
- Navigate to the "Document Upload" page
- Select files (PDF, DOCX, TXT, XLSX, CSV, images)
- Add descriptions and tags
- Upload and wait for processing

### 2. Chat with Documents
- Go to the "Chat" page
- Select your preferred model and template
- Ask questions about your documents
- Get AI responses with source citations

### 3. Search Documents
- Use the "Search" tab in Document Management
- Enter keywords or phrases
- View similarity-ranked results
- Explore document chunks and metadata

### 4. Configure System
- Visit the "Settings" page
- Choose models and templates
- Adjust parameters
- Monitor system health

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | None |
| `OPENAI_API_KEY` | OpenAI API key | None |
| `OLLAMA_BASE_URL` | Ollama server URL | http://localhost:11434 |
| `MODEL_PROVIDER` | Default model provider | gemini |
| `EMBEDDING_MODEL` | Default embedding model | all-MiniLM-L6-v2 |
| `CHROMA_DB_PATH` | ChromaDB storage path | ./data/chroma_db |
| `LOG_LEVEL` | Logging level | INFO |
| `MAX_FILE_SIZE_MB` | Max upload size | 50 |

### Embedding Models

| Model | Type | Dimensions | Best For |
|-------|------|------------|----------|
| all-MiniLM-L6-v2 | SentenceTransformer | 384 | Speed, general use |
| all-mpnet-base-v2 | SentenceTransformer | 768 | Quality, accuracy |
| text-embedding-ada-002 | OpenAI | 1536 | Multilingual, quality |
| text-embedding-3-small | OpenAI | 1536 | Cost-effective quality |
| text-embedding-3-large | OpenAI | 3072 | Highest accuracy |

### LLM Providers

#### Google Gemini
- **Models**: gemini-pro, gemini-pro-vision, gemini-2.0-flash
- **Features**: Fast, multimodal, large context
- **Setup**: Requires API key from Google AI Studio

#### Ollama
- **Models**: llama3.1, mistral, codellama, phi3
- **Features**: Local, private, customizable
- **Setup**: Install Ollama and pull models

#### OpenAI (Future)
- **Models**: gpt-4, gpt-3.5-turbo
- **Features**: High quality, reliable
- **Setup**: Requires OpenAI API key

## 🐳 Docker Deployment

### Development
```bash
docker-compose up -d
```

### Production
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Environment Configuration
```bash
# Set production environment
export ENVIRONMENT=production
export DEBUG=false
export GEMINI_API_KEY=your_key_here

docker-compose up -d
```

## 📊 Performance Tuning

### Embedding Performance
- **Batch Size**: Increase for better throughput
- **Model Selection**: Use smaller models for speed
- **Caching**: Leverage built-in embedding cache

### Search Performance
- **Chunk Size**: Optimize for your document types
- **Top K**: Limit results for faster responses
- **Similarity Threshold**: Higher values for precision

### LLM Performance
- **Temperature**: Lower for consistent responses
- **Max Tokens**: Limit for faster generation
- **Context Limit**: Reduce for speed

## 🔒 Security

### API Security
- Environment-based configuration
- Input validation and sanitization
- Request rate limiting
- CORS configuration

### Data Security
- Local vector storage
- Optional local LLM deployment
- No data sent to external services (with local setup)

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/

# API tests
pytest tests/test_api.py -v

# Service tests
pytest tests/test_services.py -v
```

## 📈 Monitoring

### Health Checks
- API: `GET /api/v1/health/`
- Detailed: `GET /api/v1/health/detailed`

### Metrics
- Document processing rates
- Response times
- Success rates
- Resource usage

### Logging
- Structured JSON logging
- Request correlation IDs
- Error tracking
- Performance monitoring

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **ChromaDB** for vector storage
- **FastAPI** for the backend framework
- **Streamlit** for the frontend
- **SentenceTransformers** for embeddings
- **Google Gemini** for LLM capabilities
- **Ollama** for local LLM deployment

## 📞 Support

- **Documentation**: [docs/](docs/)
- **Issues**: [GitHub Issues](https://github.com/your-repo/multimodal-rag-chatbot/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/multimodal-rag-chatbot/discussions)

## 🗺️ Roadmap

### Version 1.1
- [ ] More embedding models
- [ ] Advanced search filters
- [ ] Conversation history
- [ ] User authentication

### Version 1.2
- [ ] Multi-user support
- [ ] Document collaboration
- [ ] Advanced analytics
- [ ] Plugin system

### Version 2.0
- [ ] Multi-modal search (images, audio)
- [ ] Federated learning
- [ ] Advanced security features
- [ ] Enterprise features

---

**Built with ❤️ for the AI community**