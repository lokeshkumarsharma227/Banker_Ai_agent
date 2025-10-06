from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.pydantic_v1 import BaseModel, Field
import json
import re
from typing import Dict, List, Any, Optional
from config import Config
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic model for structured output
class IntentClassification(BaseModel):
    intent: str = Field(description="The classified intent: exact_lookup, aggregate, or semantic")
    operation: Optional[str] = Field(description="Operation type for aggregation: sum, avg, count, min, max, top")
    target_column: Optional[str] = Field(description="Target column for operations")
    filters: List[str] = Field(description="List of filters to apply")
    limit: Optional[int] = Field(description="Limit for top-N queries")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")

class IntentClassifier:
    def __init__(self, api_key: str = Config.GOOGLE_API_KEY, model_name: str = Config.LLM_MODEL):
        self.api_key = api_key
        self.model_name = model_name
        self.setup_langchain()
    
    def setup_langchain(self):
        """Configure LangChain with Google Gemini"""
        try:
            # Initialize LangChain Google Gemini LLM
            self.llm = ChatGoogleGenerativeAI(
                model=self.model_name,
                google_api_key=self.api_key,
                temperature=0.1,
                max_output_tokens=200,
                convert_system_message_to_human=True
            )
            
            # Setup output parser
            self.parser = JsonOutputParser(pydantic_object=IntentClassification)
            
            # Create prompt template
            self.prompt_template = ChatPromptTemplate.from_messages([
                ("system", """You are a banking query intent classifier. 
                
                Classify queries into exactly one of these intents:
                1. "exact_lookup" - fetching specific customer details (name, email, account, IFSC, balance for specific person)
                2. "aggregate" - mathematical operations (sum, average, count, min, max, top-N) across multiple records  
                3. "semantic" - descriptive questions, explanations, general banking info, policy questions
                
                For aggregate queries, extract:
                - operation: sum|avg|count|min|max|top
                - target_column: balance|age|transactions|etc
                - filters: list of names/identifiers to filter by (if any)
                - limit: number for top-N queries
                
                {format_instructions}
                
                Examples:
                Query: "What is the balance of John Doe?"
                Response: {{"intent": "exact_lookup", "operation": null, "target_column": null, "filters": ["John Doe"], "limit": null, "confidence": 0.9}}
                
                Query: "What is the sum of balances for Siya and Anya?"
                Response: {{"intent": "aggregate", "operation": "sum", "target_column": "balance", "filters": ["Siya", "Anya"], "limit": null, "confidence": 0.95}}
                
                Query: "Tell me about banking policies"
                Response: {{"intent": "semantic", "operation": null, "target_column": null, "filters": [], "limit": null, "confidence": 0.8}}
                """),
                ("human", "Classify this query: '{query}'")
            ])
            
            # Create the chain
            self.chain = self.prompt_template | self.llm | self.parser
            
            logger.info(f"LangChain initialized with Google Gemini: {self.model_name}")
            
        except Exception as e:
            logger.error(f"Failed to configure LangChain: {e}")
            raise
    
    def classify_intent(self, query: str) -> Dict[str, Any]:
        """Classify query intent and extract parameters using LangChain"""
        
        try:
            # Use LangChain chain to process the query
            result = self.chain.invoke({
                "query": query,
                "format_instructions": self.parser.get_format_instructions()
            })
            
            # Convert Pydantic model to dict and validate
            if hasattr(result, 'dict'):
                classification = result.dict()
            else:
                classification = result
            
            return self._validate_classification(classification)
            
        except Exception as e:
            logger.error(f"LangChain intent classification failed: {e}")
            return self._fallback_classification(query)
    
    def _validate_classification(self, classification: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean classification result"""
        # Ensure required fields
        classification.setdefault("intent", "semantic")
        classification.setdefault("operation", None)
        classification.setdefault("target_column", None)
        classification.setdefault("filters", [])
        classification.setdefault("limit", None)
        classification.setdefault("confidence", 0.5)
        
        # Validate intent
        if classification["intent"] not in Config.INTENTS:
            classification["intent"] = "semantic"
        
        # Validate operation
        if classification["operation"] and classification["operation"] not in Config.AGGREGATION_TYPES:
            classification["operation"] = None
        
        return classification
    
    def _fallback_classification(self, query: str) -> Dict[str, Any]:
        """Rule-based fallback classification"""
        query_lower = query.lower()
        
        # Check for aggregation keywords
        agg_keywords = {
            "sum": ["sum", "total", "add up"],
            "avg": ["average", "mean"],
            "count": ["count", "how many", "number of"],
            "min": ["minimum", "lowest", "smallest"],
            "max": ["maximum", "highest", "largest", "biggest"],
            "top": ["top", "highest", "best"]
        }
        
        for operation, keywords in agg_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                return {
                    "intent": "aggregate",
                    "operation": operation,
                    "target_column": "balance",  # default assumption
                    "filters": [],
                    "limit": None,
                    "confidence": 0.6
                }
        
        # Check for exact lookup keywords
        lookup_keywords = ["balance of", "email of", "account number", "ifsc", "phone number"]
        if any(keyword in query_lower for keyword in lookup_keywords):
            return {
                "intent": "exact_lookup",
                "operation": None,
                "target_column": None,
                "filters": [],
                "limit": None,
                "confidence": 0.7
            }
        
        # Default to semantic
        return {
            "intent": "semantic", 
            "operation": None,
            "target_column": None,
            "filters": [],
            "limit": None,
            "confidence": 0.4
        }