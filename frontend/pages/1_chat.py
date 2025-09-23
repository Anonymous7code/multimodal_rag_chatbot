"""
Chat page for the Streamlit frontend
"""
import streamlit as st
import time
from datetime import datetime
from typing import Dict, Any, List

from utils.api_client import SyncAPIClient
from utils.ui_helpers import show_chat_message, show_error, show_loading

st.set_page_config(page_title="Chat - Multimodal RAG", page_icon="💬", layout="wide")

# Initialize session state
if "api_client" not in st.session_state:
    st.session_state.api_client = SyncAPIClient()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

# Page header
st.title("💬 Chat with Your Documents")
st.markdown("Ask questions about your uploaded documents and get AI-powered answers with source citations.")

# Sidebar for chat settings
with st.sidebar:
    st.header("Chat Settings")
    
    # Model selection
    try:
        models_data = st.session_state.api_client.get_available_models()
        available_models = [model["name"] for model in models_data.get("models", [])]
        default_model = models_data.get("default_model", "gemini-pro")
    except:
        available_models = ["gemini-pro", "ollama"]
        default_model = "gemini-pro"
    
    model_provider = st.selectbox(
        "Model Provider",
        options=["gemini", "ollama"],
        help="Choose the LLM provider"
    )
    
    # Template selection
    try:
        templates_data = st.session_state.api_client.get_available_templates()
        available_templates = [t["type"] for t in templates_data.get("templates", [])]
    except:
        available_templates = ["default", "creative", "analytical", "technical"]
    
    template_type = st.selectbox(
        "Response Template",
        options=available_templates,
        help="Choose the response style"
    )
    
    # Advanced settings
    with st.expander("Advanced Settings"):
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=2.0,
            value=0.7,
            step=0.1,
            help="Higher values make responses more creative"
        )
        
        max_tokens = st.slider(
            "Max Tokens",
            min_value=100,
            max_value=8000,
            value=4000,
            step=100,
            help="Maximum length of response"
        )
        
        include_context = st.checkbox(
            "Include Document Context",
            value=True,
            help="Search and include relevant documents in response"
        )
        
        context_limit = st.slider(
            "Context Documents",
            min_value=1,
            max_value=10,
            value=5,
            help="Number of relevant documents to include"
        )
    
    # Clear chat button
    if st.button("🗑️ Clear Chat", type="secondary", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.rerun()
    
    # Export chat button
    if st.session_state.messages and st.button("📥 Export Chat", use_container_width=True):
        chat_export = []
        for msg in st.session_state.messages:
            chat_export.append(f"**{msg['role'].upper()}:** {msg['content']}\\n")
        
        export_text = "\\n".join(chat_export)
        st.download_button(
            "Download Chat History",
            data=export_text,
            file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )

# Main chat interface
chat_container = st.container()

# Display chat history
with chat_container:
    if not st.session_state.messages:
        st.info("👋 Welcome! Ask me anything about your uploaded documents.")
        
        # Suggested questions
        st.subheader("💡 Suggested Questions")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 What documents do I have?", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "What documents do I have uploaded?"})
                st.rerun()
            
            if st.button("🔍 How does this system work?", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "How does this RAG system work?"})
                st.rerun()
        
        with col2:
            if st.button("📈 Show me statistics", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Can you show me statistics about my document collection?"})
                st.rerun()
            
            if st.button("❓ Help with features", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "What features are available in this system?"})
                st.rerun()
    
    else:
        # Display chat messages
        for message in st.session_state.messages:
            show_chat_message(
                message["content"], 
                is_user=message["role"] == "user",
                metadata=message.get("metadata")
            )

# Chat input
if prompt := st.chat_input("Type your message here..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message immediately
    with chat_container:
        show_chat_message(prompt, is_user=True)
    
    # Generate response
    try:
        with st.spinner("🤔 Thinking..."):
            response_data = st.session_state.api_client.chat(
                message=prompt,
                conversation_id=st.session_state.conversation_id,
                model_provider=model_provider,
                template_type=template_type,
                temperature=temperature,
                max_tokens=max_tokens,
                include_context=include_context,
                context_limit=context_limit
            )
        
        # Extract response
        response_text = response_data.get("response", "Sorry, I couldn't generate a response.")
        
        # Update conversation ID
        if not st.session_state.conversation_id:
            st.session_state.conversation_id = response_data.get("conversation_id")
        
        # Create metadata
        metadata = {
            "processing_time": response_data.get("processing_time", 0),
            "model_used": response_data.get("model_used"),
            "sources": response_data.get("sources", []),
            "context_documents": response_data.get("context_documents", [])
        }
        
        # Add assistant message
        st.session_state.messages.append({
            "role": "assistant", 
            "content": response_text,
            "metadata": metadata
        })
        
        # Display assistant response
        with chat_container:
            show_chat_message(response_text, is_user=False, metadata=metadata)
    
    except Exception as e:
        error_msg = f"Failed to generate response: {str(e)}"
        st.session_state.messages.append({"role": "assistant", "content": error_msg})
        
        with chat_container:
            show_error(error_msg)

# Chat statistics in sidebar
if st.session_state.messages:
    with st.sidebar:
        st.divider()
        st.subheader("📊 Chat Stats")
        
        user_messages = len([m for m in st.session_state.messages if m["role"] == "user"])
        assistant_messages = len([m for m in st.session_state.messages if m["role"] == "assistant"])
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("User", user_messages)
        with col2:
            st.metric("Assistant", assistant_messages)
        
        # Average response time
        response_times = []
        for msg in st.session_state.messages:
            if msg["role"] == "assistant" and "metadata" in msg:
                if "processing_time" in msg["metadata"]:
                    response_times.append(msg["metadata"]["processing_time"])
        
        if response_times:
            avg_time = sum(response_times) / len(response_times)
            st.metric("Avg Response Time", f"{avg_time:.2f}s")