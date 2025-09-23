"""
Document upload page for the Streamlit frontend
"""
import streamlit as st
import time
from datetime import datetime
from typing import List, Optional

from utils.api_client import SyncAPIClient
from utils.ui_helpers import (
    show_document_list, show_search_results, show_collection_stats,
    show_error, format_file_size
)

st.set_page_config(page_title="Document Upload - Multimodal RAG", page_icon="📄", layout="wide")

# Initialize session state
if "api_client" not in st.session_state:
    st.session_state.api_client = SyncAPIClient()

# Page header
st.title("📄 Document Management")
st.markdown("Upload, search, and manage your documents for the RAG system.")

# Create tabs for different functionalities
tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload", "📋 Manage", "🔍 Search", "📊 Statistics"])

with tab1:
    st.subheader("Upload New Documents")
    
    # Get supported formats
    try:
        formats_data = st.session_state.api_client.get_supported_formats()
        supported_formats = formats_data.get("supported_formats", [])
        max_file_size = formats_data.get("max_file_size_mb", 50)
    except:
        supported_formats = ["pdf", "docx", "txt", "xlsx", "csv", "jpg", "png"]
        max_file_size = 50
    
    # Display supported formats
    st.info(f"**Supported formats:** {', '.join(supported_formats).upper()}")
    st.info(f"**Maximum file size:** {max_file_size} MB per file")
    
    # File upload widget
    uploaded_files = st.file_uploader(
        "Choose files to upload",
        accept_multiple_files=True,
        type=supported_formats,
        help=f"Select one or more files. Maximum size: {max_file_size}MB each"
    )
    
    # Upload form
    if uploaded_files:
        with st.form("upload_form"):
            st.write(f"**{len(uploaded_files)} file(s) selected:**")
            
            # Show file details
            for file in uploaded_files:
                file_size_mb = len(file.getvalue()) / (1024 * 1024)
                st.write(f"• {file.name} ({file_size_mb:.2f} MB)")
            
            # Optional metadata
            col1, col2 = st.columns(2)
            
            with col1:
                description = st.text_area(
                    "Description (optional)",
                    help="Add a description for these documents"
                )
            
            with col2:
                tags_input = st.text_input(
                    "Tags (optional)",
                    help="Enter comma-separated tags (e.g., research, meeting notes, reports)"
                )
            
            # Parse tags
            tags = [tag.strip() for tag in tags_input.split(",") if tag.strip()] if tags_input else []
            
            # Upload button
            submitted = st.form_submit_button("🚀 Upload Documents", type="primary", use_container_width=True)
            
            if submitted:
                progress_bar = st.progress(0)
                status_text = st.empty()
                results = []
                
                for i, file in enumerate(uploaded_files):
                    try:
                        status_text.text(f"Uploading {file.name}...")
                        progress_bar.progress((i + 1) / len(uploaded_files))
                        
                        # Upload file
                        result = st.session_state.api_client.upload_document_bytes(
                            file_content=file.getvalue(),
                            filename=file.name,
                            description=description,
                            tags=tags
                        )
                        
                        results.append({"file": file.name, "result": result, "success": True})
                        
                    except Exception as e:
                        results.append({"file": file.name, "error": str(e), "success": False})
                
                # Show results
                st.subheader("Upload Results")
                
                success_count = sum(1 for r in results if r["success"])
                failure_count = len(results) - success_count
                
                if success_count > 0:
                    st.success(f"✅ {success_count} file(s) uploaded successfully")
                
                if failure_count > 0:
                    st.error(f"❌ {failure_count} file(s) failed to upload")
                
                # Detailed results
                for result in results:
                    if result["success"]:
                        with st.expander(f"✅ {result['file']} - Success"):
                            res = result["result"]
                            st.write(f"**Document ID:** {res.get('document_id')}")
                            st.write(f"**Status:** {res.get('status')}")
                            st.write(f"**Message:** {res.get('message')}")
                    else:
                        with st.expander(f"❌ {result['file']} - Failed"):
                            st.error(f"Error: {result['error']}")

with tab2:
    st.subheader("Manage Documents")
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            options=[None, "completed", "processing", "failed"],
            format_func=lambda x: "All" if x is None else x.title()
        )
    
    with col2:
        page_size = st.selectbox(
            "Items per Page",
            options=[10, 25, 50, 100],
            index=0
        )
    
    with col3:
        if st.button("🔄 Refresh List"):
            st.rerun()
    
    # Get documents
    try:
        documents_data = st.session_state.api_client.list_documents(
            page=1,
            page_size=page_size,
            status_filter=status_filter
        )
        
        # Display documents
        if documents_data:
            action_result = show_document_list(documents_data)
            
            # Handle actions
            if action_result and action_result["action"] == "delete":
                try:
                    with st.spinner("Deleting document..."):
                        delete_result = st.session_state.api_client.delete_document(
                            action_result["document_id"]
                        )
                    st.success("✅ Document deleted successfully")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed to delete document: {str(e)}")
            
            # Pagination info
            total_count = documents_data.get("total_count", 0)
            st.write(f"Showing {len(documents_data.get('documents', []))} of {total_count} documents")
        
    except Exception as e:
        show_error(f"Failed to load documents: {str(e)}")

with tab3:
    st.subheader("Search Documents")
    st.markdown("Search for specific content within your uploaded documents.")
    
    # Search form
    with st.form("search_form"):
        search_query = st.text_input(
            "Search Query",
            help="Enter keywords or phrases to search for in your documents"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            top_k = st.slider(
                "Number of Results",
                min_value=1,
                max_value=20,
                value=5,
                help="Maximum number of results to return"
            )
        
        with col2:
            similarity_threshold = st.slider(
                "Similarity Threshold",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Minimum similarity score for results"
            )
        
        search_submitted = st.form_submit_button("🔍 Search", type="primary", use_container_width=True)
    
    # Perform search
    if search_submitted and search_query:
        try:
            with st.spinner("Searching documents..."):
                search_results = st.session_state.api_client.search_documents(
                    query=search_query,
                    top_k=top_k,
                    similarity_threshold=similarity_threshold
                )
            
            show_search_results(search_results)
            
        except Exception as e:
            show_error(f"Search failed: {str(e)}")
    
    elif search_submitted and not search_query:
        st.warning("⚠️ Please enter a search query")

with tab4:
    st.subheader("Collection Statistics")
    st.markdown("Overview of your document collection and system performance.")
    
    try:
        with st.spinner("Loading statistics..."):
            stats = st.session_state.api_client.get_collection_stats()
        
        show_collection_stats(stats)
        
        # Additional system information
        st.subheader("System Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.info(f"**Embedding Model:** {stats.get('embedding_model', 'Unknown')}")
            st.info(f"**Collection Name:** {stats.get('collection_name', 'Unknown')}")
        
        with col2:
            st.info(f"**Similarity Threshold:** {stats.get('similarity_threshold', 'Unknown')}")
            st.info(f"**Top K Results:** {stats.get('top_k_results', 'Unknown')}")
        
        # Raw data
        with st.expander("📊 Raw Statistics Data"):
            st.json(stats)
    
    except Exception as e:
        show_error(f"Failed to load statistics: {str(e)}")

# Footer with tips
st.markdown("---")
st.markdown("""
### 💡 Tips for Better Results

- **File Quality**: Ensure your documents are clear and well-formatted
- **Naming**: Use descriptive filenames for easier identification  
- **Tags**: Add relevant tags to help categorize and find documents
- **Size**: Larger documents will be automatically chunked for processing
- **Format**: PDFs and DOCX files generally provide the best text extraction quality
""")