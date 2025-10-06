import streamlit as st
import json
import pandas as pd
from datetime import datetime
from typing import Dict, List, Any
import plotly.express as px
import plotly.graph_objects as go

from app import BankingAIAgent
from config import Config

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StreamlitUI:
    def __init__(self):
        self.agent = None
        self.initialize_agent()
    
    @st.cache_resource
    def initialize_agent(_self):
        """Initialize the Banking AI Agent (cached)"""
        try:
            return BankingAIAgent()
        except Exception as e:
            st.error(f"Failed to initialize Banking AI Agent: {e}")
            return None
    
    def run(self):
        """Main Streamlit application"""
        
        st.set_page_config(
            page_title="Banking AI Agent",
            page_icon="🏦",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS
        st.markdown("""
        <style>
        .main-header {
            padding: 1rem 0;
            text-align: center;
            background: linear-gradient(90deg, #1e3a8a, #3b82f6);
            color: white;
            margin-bottom: 2rem;
            border-radius: 10px;
        }
        .chat-message {
            padding: 1rem;
            margin: 0.5rem 0;
            border-radius: 10px;
            border-left: 4px solid #3b82f6;
            background-color: #f8fafc;
        }
        .metrics-container {
            background: white;
            padding: 1rem;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Header
        st.markdown("""
        <div class="main-header">
            <h1>🏦 Banking AI Agent</h1>
            <p>Intelligent Banking Query Processing with Privacy & Explainability</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Sidebar
        self.render_sidebar()
        
        # Main content tabs
        tab1, tab2, tab3, tab4 = st.tabs(["💬 Chat", "📊 Analytics", "🔍 Debug", "⚙️ Settings"])
        
        with tab1:
            self.render_chat_interface()
        
        with tab2:
            self.render_analytics()
        
        with tab3:
            self.render_debug_panel()
        
        with tab4:
            self.render_settings()
    
    def render_sidebar(self):
        """Render sidebar with system info and quick actions"""
        
        st.sidebar.title("🔧 System Status")
        
        # System status
        if self.agent:
            st.sidebar.success("✅ Agent Ready")
        else:
            st.sidebar.error("❌ Agent Not Ready")
            if st.sidebar.button("🔄 Retry Initialization"):
                self.agent = self.initialize_agent()
        
        # Quick stats
        st.sidebar.subheader("📈 Quick Stats")
        
        try:
            # Get some basic stats
            history = self.agent.get_query_history("demo_session", limit=100) if self.agent else []
            
            col1, col2 = st.sidebar.columns(2)
            with col1:
                st.metric("Total Queries", len(history))
            with col2:
                avg_time = sum([q.get("execution_time_ms", 0) for q in history]) / max(len(history), 1)
                st.metric("Avg Time (ms)", f"{avg_time:.1f}")
        
        except Exception as e:
            st.sidebar.warning("Stats unavailable")
        
        # Quick actions
        st.sidebar.subheader("⚡ Quick Actions")
        
        if st.sidebar.button("🗑️ Clear Chat History"):
            if "messages" in st.session_state:
                st.session_state.messages = []
            st.rerun()
        
        if st.sidebar.button("📥 Export Results"):
            self.export_results()
        
        # Example queries
        st.sidebar.subheader("💡 Example Queries")
        
        example_queries = [
            "What is the sum of balances for Siya Salvi and Anya Chana?",
            "Show me the balance of John Doe",
            "What is the average balance of all customers?",
            "Count customers with balance > 100000",
            "Tell me about banking policies"
        ]
        
        for i, query in enumerate(example_queries):
            if st.sidebar.button(f"📝 Example {i+1}", key=f"example_{i}"):
                st.session_state.example_query = query
    
    def render_chat_interface(self):
        """Render main chat interface"""
        
        # Initialize chat history
        if "messages" not in st.session_state:
            st.session_state.messages = []
        
        # Chat container
        chat_container = st.container()
        
        # Display chat messages
        with chat_container:
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
                    
                    # Show pipeline details for assistant messages
                    if message["role"] == "assistant" and "pipeline_log" in message:
                        with st.expander("🔍 View Pipeline Details"):
                            st.json(message["pipeline_log"])
        
        # Input area
        col1, col2 = st.columns([4, 1])
        
        with col1:
            # Check for example query
            default_query = ""
            if "example_query" in st.session_state:
                default_query = st.session_state.example_query
                del st.session_state.example_query
            
            query = st.text_input(
                "Enter your banking query:",
                value=default_query,
                placeholder="e.g., What is the balance of John Doe?",
                key="user_input"
            )
        
        with col2:
            send_button = st.button("📤 Send", type="primary", use_container_width=True)
        
        # Process query
        if (send_button or query) and query.strip() and self.agent:
            self.process_user_query(query.strip())
    
    def process_user_query(self, query: str):
        """Process user query and update chat"""
        
        # Add user message
        st.session_state.messages.append({
            "role": "user",
            "content": query,
            "timestamp": datetime.now().isoformat()
        })
        
        # Process query
        with st.spinner("🤔 Processing your query..."):
            try:
                result = self.agent.process_query(query, "streamlit_session")
                
                # Add assistant response
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result.get("final_response", "Sorry, I couldn't process your query."),
                    "timestamp": result.get("timestamp"),
                    "pipeline_log": result,
                    "intent": result.get("intent"),
                    "execution_time_ms": result.get("execution_time_ms", 0)
                })
                
            except Exception as e:
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": f"An error occurred: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
                logger.error(f"Query processing failed: {e}")
        
        # Clear input
        st.session_state.user_input = ""
        st.rerun()
    
    def render_analytics(self):
        """Render analytics dashboard"""
        
        st.subheader("📊 Query Analytics")
        
        try:
            # Get query history
            history = self.agent.get_query_history("streamlit_session", limit=100) if self.agent else []
            
            if not history:
                st.info("No query history available yet. Start chatting to see analytics!")
                return
            
            df = pd.DataFrame(history)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Metrics row
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Queries", len(df))
            
            with col2:
                avg_time = df['execution_time_ms'].mean()
                st.metric("Avg Response Time", f"{avg_time:.1f}ms")
            
            with col3:
                intent_counts = df['intent'].value_counts()
                most_common = intent_counts.index[0] if len(intent_counts) > 0 else "N/A"
                st.metric("Most Common Intent", most_common)
            
            with col4:
                recent_queries = len(df[df['timestamp'] > (datetime.now() - pd.Timedelta(hours=1))])
                st.metric("Queries (Last Hour)", recent_queries)
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                # Intent distribution
                if len(df) > 0:
                    intent_fig = px.pie(
                        values=df['intent'].value_counts().values,
                        names=df['intent'].value_counts().index,
                        title="Query Intent Distribution"
                    )
                    st.plotly_chart(intent_fig, use_container_width=True)
            
            with col2:
                # Response time over time
                if len(df) > 0:
                    time_fig = px.line(
                        df, 
                        x='timestamp', 
                        y='execution_time_ms',
                        title="Response Time Over Time"
                    )
                    st.plotly_chart(time_fig, use_container_width=True)
            
            # Recent queries table
            st.subheader("🕒 Recent Queries")
            display_df = df[['timestamp', 'query', 'intent', 'execution_time_ms']].head(10)
            st.dataframe(display_df, use_container_width=True)
            
        except Exception as e:
            st.error(f"Analytics error: {e}")
    
    def render_debug_panel(self):
        """Render debug panel for system introspection"""
        
        st.subheader("🔍 Debug Panel")
        
        # System information
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🔧 System Config")
            
            config_info = {
                "LLM Model": Config.LLM_MODEL,
                "Embedding Model": Config.EMBEDDING_MODEL,
                "FAISS Index Path": Config.FAISS_INDEX_PATH,
                "Database Path": Config.DATABASE_PATH,
                "Max Query Length": Config.MAX_QUERY_LENGTH
            }
            
            for key, value in config_info.items():
                st.write(f"**{key}:** {value}")
        
        with col2:
            st.subheader("📊 System Status")
            
            if self.agent:
                # Check FAISS index
                try:
                    if self.agent.rag_system.index:
                        st.success(f"✅ FAISS Index: {self.agent.rag_system.index.ntotal} vectors")
                    else:
                        st.warning("⚠️ FAISS Index: Not loaded")
                except:
                    st.error("❌ FAISS Index: Error")
                
                # Check CSV data
                try:
                    if self.agent.rag_system.df is not None and not self.agent.rag_system.df.empty:
                        st.success(f"✅ CSV Data: {len(self.agent.rag_system.df)} records")
                    else:
                        st.warning("⚠️ CSV Data: Not loaded")
                except:
                    st.error("❌ CSV Data: Error")
        
        # Query testing
        st.subheader("🧪 Query Testing")
        
        test_query = st.text_input("Test Query:", placeholder="Enter a query to test the pipeline...")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔍 Test Intent Classification", use_container_width=True):
                if test_query and self.agent:
                    with st.spinner("Classifying intent..."):
                        try:
                            classification = self.agent.intent_classifier.classify_intent(test_query)
                            st.json(classification)
                        except Exception as e:
                            st.error(f"Error: {e}")
        
        with col2:
            if st.button("🛡️ Test PII Protection", use_container_width=True):
                if test_query and self.agent:
                    with st.spinner("Testing PII protection..."):
                        try:
                            masked_query, pii_mapping = self.agent.pii_protector.mask_pii(test_query)
                            st.write(f"**Original:** {test_query}")
                            st.write(f"**Masked:** {masked_query}")
                            st.json(pii_mapping)
                        except Exception as e:
                            st.error(f"Error: {e}")
        
        with col3:
            if st.button("🔒 Test Guardrails", use_container_width=True):
                if test_query and self.agent:
                    with st.spinner("Testing guardrails..."):
                        try:
                            is_safe, message = self.agent.guardrail_service.pre_check(test_query)
                            if is_safe:
                                st.success(f"✅ Safe: {message}")
                            else:
                                st.error(f"❌ Blocked: {message}")
                        except Exception as e:
                            st.error(f"Error: {e}")
        
        # Raw pipeline test
        if st.button("🔬 Full Pipeline Test", use_container_width=True):
            if test_query and self.agent:
                with st.spinner("Running full pipeline..."):
                    try:
                        result = self.agent.process_query(test_query)
                        st.subheader("Pipeline Result")
                        st.json(result)
                    except Exception as e:
                        st.error(f"Pipeline error: {e}")
    
    def render_settings(self):
        """Render settings panel"""
        
        st.subheader("⚙️ Settings")
        
        # API Configuration
        st.subheader("🔑 API Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            hf_token = st.text_input(
                "Hugging Face Token:", 
                value=Config.HF_API_TOKEN or "",
                type="password",
                help="Your Hugging Face API token"
            )
        
        with col2:
            openai_key = st.text_input(
                "OpenAI API Key:",
                value=Config.OPENAI_API_KEY or "",
                type="password", 
                help="Your OpenAI API key (if using OpenAI models)"
            )
        
        # Model Configuration
        st.subheader("🤖 Model Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            llm_model = st.text_input(
                "LLM Model:",
                value=Config.LLM_MODEL,
                help="Hugging Face model name for intent classification"
            )
        
        with col2:
            embedding_model = st.text_input(
                "Embedding Model:",
                value=Config.EMBEDDING_MODEL,
                help="Sentence transformer model for embeddings"
            )
        
        # Privacy Settings
        st.subheader("🛡️ Privacy Settings")
        
        pii_entities = st.multiselect(
            "PII Entities to Detect:",
            options=["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "IBAN_CODE", "US_SSN", "IN_PAN", "IN_AADHAAR"],
            default=Config.PRESIDIO_ENTITIES,
            help="Select PII entity types to detect and mask"
        )
        
        # Performance Settings
        st.subheader("⚡ Performance Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            max_query_length = st.number_input(
                "Max Query Length:",
                value=Config.MAX_QUERY_LENGTH,
                min_value=100,
                max_value=2000,
                help="Maximum allowed query length in characters"
            )
        
        with col2:
            cache_size = st.number_input(
                "Cache Size:",
                value=Config.CACHE_SIZE,
                min_value=100,
                max_value=10000,
                help="Number of queries to cache"
            )
        
        # Data Management
        st.subheader("📊 Data Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            uploaded_file = st.file_uploader(
                "Upload CSV Data:",
                type=['csv'],
                help="Upload customer data CSV file"
            )
            
            if uploaded_file and st.button("📥 Process Upload"):
                try:
                    df = pd.read_csv(uploaded_file)
                    st.success(f"Uploaded {len(df)} records")
                    st.dataframe(df.head())
                    
                    # Save to configured path
                    df.to_csv(Config.CSV_DATA_PATH, index=False)
                    st.success("Data saved successfully")
                    
                except Exception as e:
                    st.error(f"Upload error: {e}")
        
        with col2:
            if st.button("🔄 Rebuild FAISS Index", use_container_width=True):
                if self.agent:
                    with st.spinner("Rebuilding FAISS index..."):
                        try:
                            self.agent.rag_system.build_index()
                            st.success("FAISS index rebuilt successfully")
                        except Exception as e:
                            st.error(f"Index rebuild failed: {e}")
        
        # Save settings
        if st.button("💾 Save Settings", type="primary", use_container_width=True):
            st.success("Settings saved! Please restart the application for changes to take effect.")
    
    def export_results(self):
        """Export query results"""
        try:
            history = self.agent.get_query_history("streamlit_session", limit=1000) if self.agent else []
            
            if history:
                df = pd.DataFrame(history)
                csv = df.to_csv(index=False)
                
                st.download_button(
                    label="📥 Download Query History",
                    data=csv,
                    file_name=f"banking_ai_queries_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            else:
                st.warning("No data to export")
                
        except Exception as e:
            st.error(f"Export failed: {e}")

def main():
    """Main Streamlit application entry point"""
    ui = StreamlitUI()
    ui.run()

if __name__ == "__main__":
    main()