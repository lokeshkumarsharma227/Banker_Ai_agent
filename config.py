import os
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Google API Configuration
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    GOOGLE_PROJECT_ID = os.getenv("GOOGLE_PROJECT_ID")
    GOOGLE_LOCATION = os.getenv("GOOGLE_LOCATION", "us-central1")
    
    # API Configuration
    HF_API_TOKEN = os.getenv("HF_API_TOKEN")
    
    # LLM Configuration
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google")
    LLM_MODEL = os.getenv("LLM_MODEL", "gemini-1.5-pro")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-mpnet-base-v2")
    
    # File Paths
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "./data/faiss_index")
    DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/banking_queries.db")
    CSV_DATA_PATH = os.getenv("CSV_DATA_PATH", "./data/customer_data.csv")
    
    # Privacy Configuration
    PRESIDIO_ENTITIES = os.getenv("PRESIDIO_ENTITIES", "PERSON,EMAIL_ADDRESS,PHONE_NUMBER,CREDIT_CARD,IBAN_CODE").split(",")
    BLOCKED_FIELDS = ["aadhaar_number", "pan_full", "ssn", "credit_card_full"]
    ALLOWED_FIELDS = ["name", "email", "phone", "balance", "account_number", "ifsc_code", "age", "city"]
    
    # Performance Configuration  
    MAX_QUERY_LENGTH = int(os.getenv("MAX_QUERY_LENGTH", "500"))
    CACHE_SIZE = int(os.getenv("CACHE_SIZE", "1000"))
    BATCH_SIZE = 32
    
    # Intent Classification
    INTENTS = ["exact_lookup", "aggregate", "semantic"]
    AGGREGATION_TYPES = ["sum", "avg", "count", "min", "max", "top"]
    
    # Database Schema
    QUERY_HISTORY_SCHEMA = """
    CREATE TABLE IF NOT EXISTS query_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        original_query TEXT NOT NULL,
        masked_query TEXT,
        intent TEXT NOT NULL,
        pipeline_log TEXT,
        final_response TEXT,
        user_session TEXT,
        execution_time_ms INTEGER
    )
    """
