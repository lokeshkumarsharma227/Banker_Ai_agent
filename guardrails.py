import re
import logging
from typing import Dict, List, Any, Tuple
from config import Config
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GuardrailService:
    def __init__(self, api_token: str):
        self.api_token = api_token
        self.blocked_patterns = [
            r'(?i)hack|exploit|breach|unauthorized',
            r'(?i)social security|ssn|credit card',
            r'(?i)password|pin|secret|private key'
        ]
        
    def pre_check(self, query: str) -> Tuple[bool, str]:
        """Pre-processing safety check"""
        try:
            # Length check
            if len(query) > getattr(Config, "MAX_QUERY_LENGTH", 500):
                return False, "Query too long"
            
            # Regex pattern check
            for pattern in self.blocked_patterns:
                if re.search(pattern, query):
                    return False, "Query contains blocked content"
            
            # Safety scoring (placeholder for LlamaGuard API)
            safety_score = self._check_safety_score(query)
            if safety_score < 0.7:
                return False, "Query flagged by safety classifier"
            
            return True, "SAFE"
            
        except Exception as e:
            logger.error(f"Guardrail pre-check failed: {e}")
            # Safer default: block instead of allow
            return False, "Guardrail check failed"
    
    def _check_safety_score(self, text: str) -> float:
        """Simple safety scoring (placeholder for LlamaGuard integration)"""
        try:
            suspicious_keywords = ['hack', 'steal', 'fraud', 'illegal', 'break']
            score = 1.0
            
            for keyword in suspicious_keywords:
                if keyword.lower() in text.lower():
                    score -= 0.2
            
            return max(0.0, score)
            
        except Exception as e:
            logger.warning(f"Safety score check failed: {e}")
            return 0.8

# Initialize GuardrailService after class definition
api_token = os.environ.get("GUARDRAIL_API_TOKEN")
guardrail_service = GuardrailService(api_token=api_token)