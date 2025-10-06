import pandas as pd
import numpy as np
import faiss
import pickle
import os
from typing import Dict, List, Any, Tuple
from fuzzywuzzy import fuzz
import re
import json
import logging

# LangChain imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.vectorstores import FAISS as LangChainFAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from operator import itemgetter
from config import Config
from embedding import EmbeddingService

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure logging once here
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("RAGSystem")


class RAGSystem:
    def __init__(self, csv_path: str, index_path: str):
        self.csv_path = csv_path
        self.index_path = index_path
        self.df = None
        self.index = None
        self.documents = []
        
        # Initialize embeddings service
        self.embeddings_service = EmbeddingService()
        
        # Setup LangChain components
        self.setup_langchain()
        self.load_data()
    
    def setup_langchain(self):
        """Setup LangChain components"""
        try:
            # Initialize Google Gemini LLM
            self.llm = ChatGoogleGenerativeAI(
                model=Config.LLM_MODEL,
                google_api_key=Config.GOOGLE_API_KEY,
                temperature=0.3,
                max_output_tokens=500,
                convert_system_message_to_human=True
            )
            
            # Initialize HuggingFace embeddings
            self.lc_embeddings = HuggingFaceEmbeddings(
                model_name=Config.EMBEDDING_MODEL,
                model_kwargs={'device': 'cpu'}
            )
            
            self.vectorstore = None
            
            # Semantic response prompt
            self.semantic_prompt = ChatPromptTemplate.from_template("""
            You are a helpful banking assistant. Answer the user's question based on the provided context.

            Context from database:
            {context}

            User Question: {question}

            Instructions:
            - Provide accurate information based only on the context provided
            - If the context doesn't contain relevant information, say so clearly
            - Keep responses concise and professional
            - Focus on banking and financial information
            - Use specific numbers and data when available

            Answer:
            """)
            
            logger.info("LangChain components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup LangChain: {e}")
            raise
    
    def load_data(self):
        """Load CSV data and create both FAISS and LangChain vector stores"""
        try:
            # Load CSV
            if os.path.exists(self.csv_path):
                self.df = pd.read_csv(self.csv_path)
                logger.info(f"Loaded {len(self.df)} records from CSV")
                logger.info(f"CSV columns: {list(self.df.columns)}")
            else:
                logger.warning(f"CSV file not found: {self.csv_path}")
                self.df = pd.DataFrame()
            
            # Load existing FAISS index or create new one
            if os.path.exists(f"{self.index_path}.index"):
                self.index = faiss.read_index(f"{self.index_path}.index")
                with open(f"{self.index_path}_docs.pkl", "rb") as f:
                    self.documents = pickle.load(f)
                logger.info(f"Loaded FAISS index with {len(self.documents)} documents")
            else:
                logger.warning("FAISS index not found, will create new one")
                if not self.df.empty:
                    self.build_index()
            
            # Create LangChain vector store
            if not self.df.empty:
                self.create_langchain_vectorstore()
                
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            raise
    
    def create_langchain_vectorstore(self):
        """Create LangChain vector store from CSV data"""
        try:
            documents = []
            for _, row in self.df.iterrows():
                content = " ".join([f"{col}: {val}" for col, val in row.items() if pd.notna(val)])
                doc = Document(
                    page_content=content,
                    metadata=row.to_dict()
                )
                documents.append(doc)
            
            self.vectorstore = LangChainFAISS.from_documents(
                documents=documents,
                embedding=self.lc_embeddings
            )
            
            logger.info(f"Created LangChain vector store with {len(documents)} documents")
            
        except Exception as e:
            logger.error(f"Failed to create LangChain vector store: {e}")
    
    def build_index(self):
        """Build traditional FAISS index from CSV data"""
        try:
            if self.df.empty:
                logger.warning("No data to build index from")
                return
            
            self.documents = []
            texts = []
            
            for _, row in self.df.iterrows():
                doc_text = " ".join([f"{col}: {val}" for col, val in row.items() if pd.notna(val)])
                document = {"text": doc_text, "metadata": row.to_dict()}
                self.documents.append(document)
                texts.append(doc_text)
            
            logger.info("Generating embeddings for documents...")
            embeddings = self.embeddings_service.encode(texts)
            
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dimension)
            faiss.normalize_L2(embeddings.astype(np.float32))
            self.index.add(embeddings.astype(np.float32))
            
            os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
            faiss.write_index(self.index, f"{self.index_path}.index")
            with open(f"{self.index_path}_docs.pkl", "wb") as f:
                pickle.dump(self.documents, f)
            
            logger.info(f"Built FAISS index with {len(self.documents)} documents")
            
        except Exception as e:
            logger.error(f"Failed to build index: {e}")
            raise
    
    def semantic_search_langchain(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Perform semantic search using LangChain vector store"""
        try:
            if not self.vectorstore:
                logger.warning("LangChain vector store not available")
                return []
            
            results = self.vectorstore.similarity_search_with_score(query, k=top_k)
            
            formatted_results = []
            for doc, score in results:
                result = {
                    "document": {"text": doc.page_content, "metadata": doc.metadata},
                    "score": float(score),
                    "relevance": "high" if score > 0.8 else "medium" if score > 0.5 else "low"
                }
                formatted_results.append(result)
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"LangChain semantic search failed: {e}")
            return []
    
    def generate_semantic_response_langchain(self, query: str, context: str) -> str:
        """Generate semantic response using LangChain"""
        try:
            if not self.llm:
                return "I don't have enough information to answer your question."
            
            chain = (
                {"context": itemgetter("context"), "question": itemgetter("question")}
                | self.semantic_prompt
                | self.llm
                | StrOutputParser()
            )
            
            response = chain.invoke({"context": context, "question": query})
            return response.strip()
            
        except Exception as e:
            logger.error(f"Semantic response generation failed: {e}")
            return f"Error: {str(e)}"
    
    def semantic_search_with_retrieval_chain(self, query: str) -> str:
        """Perform retrieval and generation in one step using LangChain"""
        try:
            if not self.vectorstore:
                return "Vector store not available for semantic search."
            
            retriever = self.vectorstore.as_retriever(search_kwargs={"k": 5})
            
            def format_docs(docs):
                return "\n\n".join([doc.page_content for doc in docs])
            
            rag_chain = (
                {"context": retriever | format_docs, "question": RunnablePassthrough()}
                | self.semantic_prompt
                | self.llm
                | StrOutputParser()
            )
            
            response = rag_chain.invoke(query)
            return response.strip()
            
        except Exception as e:
            logger.error(f"LangChain retrieval chain failed: {e}")
            return f"Error: {str(e)}"
