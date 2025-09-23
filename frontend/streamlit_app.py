"""
Main Streamlit application for multimodal RAG chatbot
"""
import streamlit as st
import os
import sys
from pathlib import Path

# Add the current directory to Python path for imports
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from utils.api_client import SyncAPIClient
from utils.ui_helpers import create_sidebar_info, show_api_status


# Page configuration
st.set_page_config(
    page_title="Multimodal RAG Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/your-repo/multimodal-rag-chatbot',
        'Report a bug': 'https://github.com/your-repo/multimodal-rag-chatbot/issues',
        'About': """
        # Multimodal RAG Chatbot
        
        A production-grade multimodal RAG (Retrieval-Augmented Generation) chatbot 
        that supports multiple document types and LLM providers.
        
        **Features:**
        - Multi-format document processing (PDF, DOCX, TXT, XLSX, CSV, Images)
        - Multiple embedding models (SentenceTransformers, OpenAI)
        - Multiple LLM providers (Gemini, Ollama, OpenAI)
        - Customizable prompt templates
        - Real-time chat with streaming responses
        - Document search and management
        
        **Version:** 1.0.0
        """
    }
)

# Initialize session state
if "api_client" not in st.session_state:
    api_base_url = os.getenv("API_BASE_URL", "http://localhost:8000")
    st.session_state.api_client = SyncAPIClient(api_base_url)

if "api_connected" not in st.session_state:
    st.session_state.api_connected = False

# Create sidebar
create_sidebar_info()

# Main page content
st.title("🤖 Multimodal RAG Chatbot")
st.markdown("### Welcome to the production-grade multimodal RAG system")

# API connection check
with st.container():
    st.subheader("🔌 API Connection")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        api_url = st.text_input(
            "API Base URL", 
            value=os.getenv("API_BASE_URL", "http://localhost:8000"),
            help="Enter the base URL of your FastAPI backend"
        )
    
    with col2:
        st.write("")  # Add some spacing
        st.write("")
        if st.button("Test Connection", type="primary"):
            try:
                st.session_state.api_client = SyncAPIClient(api_url)
                health = st.session_state.api_client.health_check()
                show_api_status(health)
                st.session_state.api_connected = health.get("status") == "healthy"
            except Exception as e:
                st.error(f"❌ Cannot connect to API: {str(e)}")
                st.session_state.api_connected = False

# Show connection status
if st.session_state.api_connected:
    st.success("✅ Connected to API backend")
else:
    st.warning("⚠️ Not connected to API backend. Please check your connection.")

# Quick start guide
st.subheader("🚀 Quick Start Guide")

tab1, tab2, tab3 = st.tabs(["📄 Upload Documents", "💬 Chat", "⚙️ Settings"])

with tab1:
    st.markdown("""
    #### Upload Your Documents
    
    1. Navigate to the **Document Upload** page
    2. Select files to upload (PDF, DOCX, TXT, XLSX, CSV, or images)
    3. Add optional descriptions and tags
    4. Click upload to process documents
    
    **Supported formats:** PDF, DOCX, TXT, XLSX, CSV, JPG, PNG, GIF, BMP
    **Maximum file size:** 50 MB per file
    """)
    
    if st.button("Go to Document Upload →"):
        st.switch_page("pages/2_document_upload.py")

with tab2:
    st.markdown("""
    #### Start Chatting
    
    1. Navigate to the **Chat** page
    2. Type your question or message
    3. The system will search relevant documents
    4. Get AI-generated responses with sources
    
    **Features:**
    - Context-aware responses
    - Source citations
    - Multiple LLM providers
    - Customizable templates
    """)
    
    if st.button("Go to Chat →"):
        st.switch_page("pages/1_chat.py")

with tab3:
    st.markdown("""
    #### Customize Settings
    
    1. Navigate to the **Settings** page
    2. Choose your preferred LLM provider
    3. Select embedding models
    4. Adjust response parameters
    5. Manage prompt templates
    
    **Options:**
    - Model provider selection (Gemini, Ollama)
    - Temperature and token limits
    - Template customization
    """)
    
    if st.button("Go to Settings →"):
        st.switch_page("pages/3_settings.py")

# System overview
if st.session_state.api_connected:
    st.subheader("📊 System Overview")
    
    try:
        with st.spinner("Loading system information..."):
            stats = st.session_state.api_client.get_collection_stats()
            health = st.session_state.api_client.detailed_health_check()
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_docs = stats.get("total_documents", 0)
            st.metric("📄 Total Documents", total_docs)
        
        with col2:
            total_chunks = stats.get("total_chunks", 0)
            st.metric("🔍 Total Chunks", total_chunks)
        
        with col3:
            vector_count = stats.get("vector_count", 0)
            st.metric("🔢 Vector Count", vector_count)
        
        with col4:
            completed = stats.get("completed_documents", 0)
            success_rate = (completed / total_docs * 100) if total_docs > 0 else 0
            st.metric("✅ Success Rate", f"{success_rate:.1f}%")
        
        # Service status
        if "services" in health:
            st.subheader("🛠️ Service Status")
            services = health["services"]
            
            service_cols = st.columns(len(services))
            for i, (service, status) in enumerate(services.items()):
                with service_cols[i]:
                    status_icon = "✅" if status else "❌"
                    service_name = service.replace('_', ' ').title()
                    st.metric(f"{status_icon} {service_name}", "Online" if status else "Offline")
        
        # Quick actions
        st.subheader("⚡ Quick Actions")
        action_col1, action_col2, action_col3 = st.columns(3)
        
        with action_col1:
            if st.button("🔄 Refresh Stats", use_container_width=True):
                st.rerun()
        
        with action_col2:
            if st.button("📊 View Details", use_container_width=True):
                with st.expander("Detailed Statistics", expanded=True):
                    st.json(stats)
        
        with action_col3:
            if st.button("🏥 Health Check", use_container_width=True):
                with st.expander("Health Details", expanded=True):
                    st.json(health)
    
    except Exception as e:
        st.error(f"Failed to load system information: {str(e)}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
        <p><strong>Multimodal RAG Chatbot v1.0.0</strong></p>
        <p>Built with FastAPI, Streamlit, ChromaDB, and advanced LLM integration</p>
    </div>
    """,
    unsafe_allow_html=True
)