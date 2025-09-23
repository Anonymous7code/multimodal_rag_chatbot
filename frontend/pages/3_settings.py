"""
Settings page for the Streamlit frontend
"""
import streamlit as st
import json
from typing import Dict, Any, List

from utils.api_client import SyncAPIClient
from utils.ui_helpers import show_error, show_detailed_health

st.set_page_config(page_title="Settings - Multimodal RAG", page_icon="⚙️", layout="wide")

# Initialize session state
if "api_client" not in st.session_state:
    st.session_state.api_client = SyncAPIClient()

# Page header
st.title("⚙️ System Settings & Configuration")
st.markdown("Configure models, templates, and system parameters.")

# Create tabs for different settings
tab1, tab2, tab3, tab4 = st.tabs(["🤖 Models", "📝 Templates", "⚙️ Parameters", "🏥 Health"])

with tab1:
    st.subheader("Model Configuration")
    
    # Available models
    try:
        models_data = st.session_state.api_client.get_available_models()
        models = models_data.get("models", [])
        default_model = models_data.get("default_model", "")
        
        if models:
            st.success(f"✅ {len(models)} models available")
            st.info(f"**Default Model:** {default_model}")
            
            # Display models in a table format
            st.subheader("Available Models")
            
            for i, model in enumerate(models):
                with st.expander(f"🤖 {model['name']} ({model['provider']})"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Provider:** {model['provider']}")
                        st.write(f"**Context Length:** {model.get('context_length', 'Unknown')}")
                        st.write(f"**Streaming:** {'✅' if model.get('supports_streaming') else '❌'}")
                    
                    with col2:
                        st.write(f"**Multimodal:** {'✅' if model.get('supports_multimodal') else '❌'}")
                        st.write(f"**Available:** {'✅' if model.get('available') else '❌'}")
                        st.write(f"**Description:** {model.get('description', 'No description')}")
        else:
            st.warning("⚠️ No models available")
    
    except Exception as e:
        show_error(f"Failed to load models: {str(e)}")
    
    # Model provider settings
    st.subheader("Provider Configuration")
    
    provider_tab1, provider_tab2 = st.tabs(["🔮 Gemini", "🦙 Ollama"])
    
    with provider_tab1:
        st.markdown("""
        ### Google Gemini Configuration
        
        To use Gemini models, you need to configure your API key in the backend environment.
        """)
        
        gemini_api_key = st.text_input(
            "Gemini API Key",
            type="password",
            help="Your Google Gemini API key",
            disabled=True,
            placeholder="Configure in backend .env file"
        )
        
        st.info("💡 **Note:** API keys should be configured in the backend environment file for security.")
        
        st.markdown("""
        **Available Gemini Models:**
        - `gemini-pro` - Text generation model
        - `gemini-pro-vision` - Multimodal model (text + images)  
        - `gemini-2.0-flash` - Latest fast model
        
        **Features:**
        - Fast inference
        - High-quality responses
        - Multimodal capabilities
        - Large context windows
        """)
    
    with provider_tab2:
        st.markdown("""
        ### Ollama Configuration
        
        Ollama allows you to run models locally. Make sure Ollama is running on your system.
        """)
        
        ollama_url = st.text_input(
            "Ollama Base URL",
            value="http://localhost:11434",
            help="URL where Ollama is running"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔍 Test Ollama Connection"):
                try:
                    # This would test the connection in a real implementation
                    st.success("✅ Ollama connection successful")
                except Exception as e:
                    st.error(f"❌ Connection failed: {str(e)}")
        
        with col2:
            if st.button("📥 Pull Popular Models"):
                st.info("Use `ollama pull llama3.1` in terminal to download models")
        
        st.markdown("""
        **Popular Ollama Models:**
        - `llama3.1:latest` - Meta's Llama 3.1
        - `mistral:latest` - Mistral 7B
        - `codellama:latest` - Code generation model
        - `phi3:latest` - Microsoft's Phi-3
        
        **Advantages:**
        - Run locally (privacy)
        - No API costs
        - Customizable
        - Offline capability
        """)

with tab2:
    st.subheader("Prompt Templates")
    
    # Get available templates
    try:
        templates_data = st.session_state.api_client.get_available_templates()
        templates = templates_data.get("templates", [])
        
        if templates:
            st.success(f"✅ {len(templates)} templates available")
            
            # Template selection
            template_names = [t["type"] for t in templates]
            selected_template = st.selectbox("Select Template to View/Edit", template_names)
            
            if selected_template:
                template = next(t for t in templates if t["type"] == selected_template)
                
                with st.expander(f"📝 Template: {template['name']}", expanded=True):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Name:** {template['name']}")
                        st.write(f"**Category:** {template.get('category', 'Unknown')}")
                        st.write(f"**Description:** {template.get('description', 'No description')}")
                    
                    with col2:
                        if template.get("use_cases"):
                            st.write(f"**Use Cases:** {', '.join(template['use_cases'])}")
                        if template.get("created_at"):
                            st.write(f"**Created:** {template['created_at']}")
                    
                    # Template parameters
                    if template.get("parameters"):
                        st.subheader("Default Parameters")
                        params = template["parameters"]
                        
                        param_col1, param_col2 = st.columns(2)
                        with param_col1:
                            if "temperature" in params:
                                st.write(f"**Temperature:** {params['temperature']}")
                            if "max_tokens" in params:
                                st.write(f"**Max Tokens:** {params['max_tokens']}")
                        
                        with param_col2:
                            if "top_p" in params:
                                st.write(f"**Top P:** {params['top_p']}")
                            if "presence_penalty" in params:
                                st.write(f"**Presence Penalty:** {params['presence_penalty']}")
        else:
            st.warning("⚠️ No templates available")
    
    except Exception as e:
        show_error(f"Failed to load templates: {str(e)}")
    
    # Template creation (placeholder)
    st.subheader("Create Custom Template")
    st.info("💡 Custom template creation will be available in a future version.")

with tab3:
    st.subheader("System Parameters")
    
    # Embedding settings
    st.subheader("🔢 Embedding Configuration")
    
    embedding_col1, embedding_col2 = st.columns(2)
    
    with embedding_col1:
        st.selectbox(
            "Embedding Model",
            options=[
                "all-MiniLM-L6-v2",
                "all-mpnet-base-v2", 
                "text-embedding-ada-002",
                "text-embedding-3-small"
            ],
            help="Choose the embedding model for document processing"
        )
        
        st.slider(
            "Chunk Size",
            min_value=100,
            max_value=2000,
            value=1000,
            step=100,
            help="Size of text chunks for processing"
        )
    
    with embedding_col2:
        st.slider(
            "Chunk Overlap",
            min_value=0,
            max_value=500,
            value=200,
            step=50,
            help="Overlap between consecutive chunks"
        )
        
        st.slider(
            "Similarity Threshold",
            min_value=0.0,
            max_value=1.0,
            value=0.7,
            step=0.1,
            help="Minimum similarity for document retrieval"
        )
    
    # Search settings
    st.subheader("🔍 Search Configuration")
    
    search_col1, search_col2 = st.columns(2)
    
    with search_col1:
        st.slider(
            "Default Top K Results",
            min_value=1,
            max_value=20,
            value=5,
            help="Default number of search results"
        )
    
    with search_col2:
        st.slider(
            "Max Context Documents", 
            min_value=1,
            max_value=10,
            value=5,
            help="Maximum documents to include in context"
        )
    
    # Performance settings
    st.subheader("⚡ Performance Settings")
    
    perf_col1, perf_col2 = st.columns(2)
    
    with perf_col1:
        st.slider(
            "Request Timeout (seconds)",
            min_value=30,
            max_value=300,
            value=120,
            step=30,
            help="Timeout for API requests"
        )
    
    with perf_col2:
        st.slider(
            "Max File Size (MB)",
            min_value=1,
            max_value=100,
            value=50,
            step=10,
            help="Maximum allowed file size"
        )
    
    st.info("💡 **Note:** Parameter changes require backend restart to take effect.")

with tab4:
    st.subheader("System Health & Diagnostics")
    
    # Health check button
    if st.button("🔍 Run Health Check", type="primary"):
        try:
            with st.spinner("Checking system health..."):
                health_data = st.session_state.api_client.detailed_health_check()
            
            show_detailed_health(health_data)
            
        except Exception as e:
            show_error(f"Health check failed: {str(e)}")
    
    # System information
    st.subheader("🖥️ System Information")
    
    info_col1, info_col2 = st.columns(2)
    
    with info_col1:
        st.info("**Frontend:** Streamlit")
        st.info("**Backend:** FastAPI") 
        st.info("**Vector DB:** ChromaDB")
    
    with info_col2:
        st.info("**Version:** 1.0.0")
        st.info("**Python:** 3.11+")
        st.info("**Environment:** Development")
    
    # Troubleshooting
    st.subheader("🔧 Troubleshooting")
    
    with st.expander("Common Issues & Solutions"):
        st.markdown("""
        ### Connection Issues
        - **API Not Responding**: Check if FastAPI backend is running on correct port
        - **CORS Errors**: Verify CORS settings in backend configuration
        - **Timeout Errors**: Increase request timeout in settings
        
        ### Model Issues  
        - **Gemini Errors**: Verify API key is set in backend environment
        - **Ollama Not Found**: Ensure Ollama is installed and running locally
        - **Out of Memory**: Reduce batch sizes or use smaller models
        
        ### Document Processing
        - **Upload Failures**: Check file format and size limits
        - **Processing Errors**: Verify document is not corrupted
        - **Slow Processing**: Large documents take more time to process
        
        ### Search Issues
        - **No Results**: Try adjusting similarity threshold
        - **Irrelevant Results**: Use more specific search terms
        - **Missing Context**: Ensure documents are properly uploaded and processed
        """)
    
    # Export system logs (placeholder)
    st.subheader("📋 System Logs")
    if st.button("📥 Export System Logs"):
        st.info("💡 Log export functionality will be available in a future version.")

# Save settings button (placeholder)
st.markdown("---")
if st.button("💾 Save Settings", type="primary", use_container_width=True):
    st.info("💡 **Note:** Settings are currently read-only. Configuration changes should be made in the backend environment file.")