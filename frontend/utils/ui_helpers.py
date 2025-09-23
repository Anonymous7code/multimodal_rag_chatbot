"""
UI helper functions for Streamlit frontend
"""
import streamlit as st
from typing import Dict, Any, List, Optional
import time
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime


def show_api_status(health_data: Dict[str, Any]):
    """Display API health status"""
    if health_data.get("status") == "healthy":
        st.success("✅ API is healthy")
    elif health_data.get("status") == "degraded":
        st.warning("⚠️ API is degraded")
    else:
        st.error("❌ API is unhealthy")
        if "error" in health_data:
            st.error(f"Error: {health_data['error']}")


def show_detailed_health(health_data: Dict[str, Any]):
    """Display detailed health information"""
    if "services" in health_data:
        st.subheader("Service Status")
        
        services = health_data["services"]
        for service, status in services.items():
            if status:
                st.success(f"✅ {service.replace('_', ' ').title()}")
            else:
                st.error(f"❌ {service.replace('_', ' ').title()}")
    
    if "statistics" in health_data:
        st.subheader("Statistics")
        stats = health_data["statistics"]
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Documents", stats.get("total_documents", 0))
            st.metric("Completed Documents", stats.get("completed_documents", 0))
        
        with col2:
            st.metric("Total Chunks", stats.get("total_chunks", 0))
            st.metric("Vector Count", stats.get("vector_count", 0))
        
        with col3:
            st.metric("Failed Documents", stats.get("failed_documents", 0))
            if "embedding_model" in stats:
                st.info(f"Embedding Model: {stats['embedding_model']}")


def show_collection_stats(stats: Dict[str, Any]):
    """Display collection statistics with visualizations"""
    if not stats:
        st.warning("No statistics available")
        return
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Documents", stats.get("total_documents", 0))
    
    with col2:
        st.metric("Total Chunks", stats.get("total_chunks", 0))
    
    with col3:
        st.metric("Vector Count", stats.get("vector_count", 0))
    
    with col4:
        completed = stats.get("completed_documents", 0)
        total = stats.get("total_documents", 1)
        success_rate = (completed / total * 100) if total > 0 else 0
        st.metric("Success Rate", f"{success_rate:.1f}%")
    
    # Document type distribution
    if "document_type_distribution" in stats:
        type_dist = stats["document_type_distribution"]
        if type_dist:
            st.subheader("Document Type Distribution")
            
            # Create pie chart
            labels = list(type_dist.keys())
            values = list(type_dist.values())
            
            fig = px.pie(
                values=values, 
                names=labels, 
                title="Document Types"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Configuration info
    st.subheader("Configuration")
    config_col1, config_col2 = st.columns(2)
    
    with config_col1:
        st.info(f"**Embedding Model:** {stats.get('embedding_model', 'Unknown')}")
        st.info(f"**Collection:** {stats.get('collection_name', 'Unknown')}")
    
    with config_col2:
        st.info(f"**Similarity Threshold:** {stats.get('similarity_threshold', 'Unknown')}")
        st.info(f"**Top K Results:** {stats.get('top_k_results', 'Unknown')}")


def show_document_list(documents_data: Dict[str, Any]):
    """Display document list with actions"""
    if not documents_data.get("documents"):
        st.info("No documents found")
        return
    
    documents = documents_data["documents"]
    
    # Convert to DataFrame for better display
    doc_rows = []
    for doc in documents:
        doc_rows.append({
            "ID": doc["id"][:8] + "...",
            "Filename": doc["filename"],
            "Type": doc["document_type"],
            "Status": doc["processing_status"],
            "Chunks": doc.get("chunk_count", 0),
            "Size": format_file_size(doc.get("size", 0)),
            "Uploaded": format_datetime(doc["upload_timestamp"]),
            "Description": doc.get("description", "")[:50] + "..." if doc.get("description", "") else ""
        })
    
    df = pd.DataFrame(doc_rows)
    
    # Display with selection
    event = st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )
    
    # Action buttons for selected document
    if event.selection.rows:
        selected_idx = event.selection.rows[0]
        selected_doc = documents[selected_idx]
        
        st.write(f"**Selected:** {selected_doc['filename']}")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("View Details"):
                show_document_details(selected_doc)
        
        with col2:
            if st.button("Delete Document", type="secondary"):
                if st.button("Confirm Delete", type="primary"):
                    return {"action": "delete", "document_id": selected_doc["id"]}
        
        with col3:
            if selected_doc.get("tags"):
                st.write("**Tags:**", ", ".join(selected_doc["tags"]))
    
    return None


def show_document_details(document: Dict[str, Any]):
    """Show detailed document information"""
    st.subheader(f"Document: {document['filename']}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**ID:**", document["id"])
        st.write("**Type:**", document["document_type"])
        st.write("**Status:**", document["processing_status"])
        st.write("**Size:**", format_file_size(document.get("size", 0)))
    
    with col2:
        st.write("**Chunks:**", document.get("chunk_count", 0))
        st.write("**Uploaded:**", format_datetime(document["upload_timestamp"]))
        if document.get("description"):
            st.write("**Description:**", document["description"])
    
    if document.get("tags"):
        st.write("**Tags:**", ", ".join(document["tags"]))
    
    if document.get("metadata"):
        with st.expander("Metadata"):
            st.json(document["metadata"])


def show_search_results(results_data: Dict[str, Any]):
    """Display search results"""
    if not results_data.get("results"):
        st.info("No results found")
        return
    
    results = results_data["results"]
    
    st.write(f"Found {len(results)} results in {results_data.get('processing_time', 0):.2f}s")
    
    for i, result in enumerate(results):
        with st.expander(f"Result {i+1} - Similarity: {result['similarity_score']:.3f}"):
            st.write("**Content:**")
            st.write(result["content"])
            
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Document ID:**", result["document_id"])
            with col2:
                st.write("**Chunk ID:**", result["chunk_id"])
            
            if result.get("metadata"):
                with st.expander("Metadata"):
                    st.json(result["metadata"])


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def format_datetime(dt_string: str) -> str:
    """Format datetime string for display"""
    try:
        dt = datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M")
    except:
        return dt_string


def show_chat_message(message: str, is_user: bool = True, metadata: Optional[Dict] = None):
    """Display a chat message"""
    if is_user:
        with st.chat_message("user"):
            st.write(message)
    else:
        with st.chat_message("assistant"):
            st.write(message)
            
            if metadata:
                with st.expander("Response Details"):
                    if metadata.get("processing_time"):
                        st.write(f"**Processing Time:** {metadata['processing_time']:.2f}s")
                    if metadata.get("model_used"):
                        st.write(f"**Model Used:** {metadata['model_used']}")
                    if metadata.get("sources"):
                        st.write(f"**Sources Found:** {len(metadata['sources'])}")
                        for source in metadata["sources"][:3]:  # Show top 3
                            st.write(f"- {source.get('content_preview', '')}")


def show_error(error_message: str, details: Optional[Dict] = None):
    """Display error message"""
    st.error(f"❌ {error_message}")
    
    if details:
        with st.expander("Error Details"):
            st.json(details)


def show_loading():
    """Show loading spinner"""
    return st.spinner("Processing...")


def create_sidebar_info():
    """Create sidebar with app information"""
    with st.sidebar:
        st.header("Multimodal RAG Chatbot")
        st.write("A production-grade RAG system supporting multiple document types and LLM providers.")
        
        st.subheader("Features")
        st.write("• 📄 Multi-format document processing")
        st.write("• 🤖 Multiple LLM providers")
        st.write("• 🔍 Semantic search")
        st.write("• 💬 Interactive chat")
        st.write("• ⚙️ Customizable templates")
        
        st.subheader("Supported Formats")
        st.write("PDF, DOCX, TXT, XLSX, CSV, Images")
        
        # API Status check
        st.subheader("API Status")
        if st.button("Check Status"):
            try:
                from .api_client import SyncAPIClient
                client = SyncAPIClient()
                health = client.health_check()
                show_api_status(health)
            except Exception as e:
                st.error(f"Cannot connect to API: {str(e)}")