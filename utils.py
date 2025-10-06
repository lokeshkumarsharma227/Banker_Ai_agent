import re
import json
import time
import sqlite3
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from langdetect import detect
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Utils:
    @staticmethod
    def detect_language(text: str) -> str:
        """Detect language of input text"""
        try:
            return detect(text)
        except:
            return "en"  # default to English
    
    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for better matching"""
        return re.sub(r'\s+', ' ', text.lower().strip())
    
    @staticmethod
    def generate_session_id(query: str) -> str:
        """Generate unique session ID"""
        return hashlib.md5(f"{query}_{datetime.now().isoformat()}".encode()).hexdigest()[:12]
    
    @staticmethod
    def measure_time(func):
        """Decorator to measure execution time"""
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            if hasattr(result, '__dict__'):
                result.execution_time_ms = execution_time
            return result
        return wrapper
    
    @staticmethod
    def create_database(db_path: str, schema: str):
        """Create database with schema"""
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.execute(schema)
        conn.commit()
        conn.close()
    
    @staticmethod
    def log_query(db_path: str, query_data: Dict[str, Any]):
        """Log query to database"""
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("""
                INSERT INTO query_history 
                (timestamp, original_query, masked_query, intent, pipeline_log, final_response, user_session, execution_time_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                query_data.get("original_query"),
                query_data.get("masked_query"),
                query_data.get("intent"),
                json.dumps(query_data.get("pipeline_log", {})),
                query_data.get("final_response"),
                query_data.get("user_session"),
                query_data.get("execution_time_ms", 0)
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to log query: {e}")