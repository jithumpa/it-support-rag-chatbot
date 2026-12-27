import streamlit as st
from agent import get_agent
from rag_system import RAGSystem
from session_manager import SessionManager
from datetime import datetime

st.set_page_config(page_title="IT Support Chatbot", page_icon="🛠️", layout="wide")

if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
if "agent" not in st.session_state:
    st.session_state.agent = get_agent()
if "rag_system" not in st.session_state:
    st.session_state.rag_system = RAGSystem()
    kb_result = st.session_state.rag_system.ingest_from_file("it_sector.txt", chunk_size=500)
if "session_manager" not in st.session_state:
    st.session_state.session_manager = SessionManager()
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = f"session_{datetime.now().timestamp()}"

with st.sidebar:
    st.title("🛠️ IT Support Assistant")
    mode = st.radio("Select Mode:", ["Chat", "Create Ticket", "Check Ticket", "Knowledge Base"])
    max_turns = st.slider("Max Turns", 1, 20, 10)

if mode == "Chat":
    st.header("💬 IT Support Chat")
    
    for message in st.session_state.conversation_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    if user_input := st.chat_input("Ask me something..."):
        st.session_state.conversation_history.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = st.session_state.agent.process_message(user_input, st.session_state.current_session_id)
                    bot_response = response.get("response", "I couldn't generate a response.")
                    st.write(bot_response)
                    st.session_state.conversation_history.append({"role": "assistant", "content": bot_response})
                except Exception as e:
                    st.error(f"Error: {str(e)}")

elif mode == "Create Ticket":
    st.header("📋 Create Support Ticket")
    with st.form("ticket_form"):
        issue = st.text_input("Issue Title", placeholder="e.g., Cannot connect to WiFi")
        priority = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"])
        submitted = st.form_submit_button("📋 Create Ticket")
        
        if submitted and issue:
            try:
                result = st.session_state.agent.tool_executor.execute_tool("create_ticket", {"issue": issue, "priority": priority})
                if result.get("ticket_id"):
                    st.success(f"✅ Ticket created: {result['ticket_id']}")
                else:
                    st.error("Failed to create ticket")
            except Exception as e:
                st.error(f"Error: {str(e)}")

elif mode == "Check Ticket":
    st.header("🔍 Check Ticket Status")
    ticket_id = st.text_input("Enter Ticket ID")
    if ticket_id:
        try:
            result = st.session_state.agent.tool_executor.execute_tool("get_ticket_status", {"ticket_id": ticket_id})
            if result.get("ticket_id"):
                st.write(f"**Status:** {result.get('status')}")
                st.write(f"**Priority:** {result.get('priority')}")
            else:
                st.warning("Ticket not found")
        except Exception as e:
            st.error(f"Error: {str(e)}")

elif mode == "Knowledge Base":
    st.header("📚 Knowledge Base")
    query = st.text_input("Search IT documentation...")
    if query:
        try:
            results = st.session_state.rag_system.retrieve(query, top_k=3)
            if results:
                st.success(f"Found {len(results)} results")
                for i, result in enumerate(results, 1):
                    with st.expander(f"Result {i}"):
                        st.write(result.get("content"))
            else:
                st.info("No results found")
        except Exception as e:
            st.error(f"Error: {str(e)}")

st.markdown("---")
st.markdown("IT Support Chatbot | Powered by Claude AI + AWS Bedrock")
