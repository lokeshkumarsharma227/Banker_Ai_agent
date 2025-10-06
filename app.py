import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime

from config import Config
from utils import Utils
from pii_protection import PIIProtector
from intent_classifier import IntentClassifier
from rag import RAGSystem
from guardrails import GuardrailService
from embedding import EmbeddingService

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BankingAIAgent:
    def __init__(self):
        # Initialize components
        self.config = Config()
        self.pii_protector = PIIProtector(Config.PRESIDIO_ENTITIES)
        self.intent_classifier = IntentClassifier()
        self.rag_system = RAGSystem(Config.CSV_DATA_PATH, Config.FAISS_INDEX_PATH)
        self.guardrail_service = GuardrailService()
        self.embedding_service = EmbeddingService()
        
        # Initialize database
        Utils.create_database(Config.DATABASE_PATH, Config.QUERY_HISTORY_SCHEMA)
        
        # Query history for context
        self.query_history = []
        
        logger.info("Banking AI Agent initialized successfully")
    
    @Utils.measure_time
    def process_query(self, query: str, user_session: Optional[str] = None) -> Dict[str, Any]:
        """Main query processing pipeline"""
        
        # Initialize response structure
        pipeline_log = {
            "original_query": query,
            "language": Utils.detect_language(query),
            "timestamp": datetime.now().isoformat(),
            "user_session": user_session or Utils.generate_session_id(query),
            "steps": []
        }
        
        try:
            # Step 1: Pre-guardrails check
            pipeline_log["steps"].append("1. Pre-guardrails check")
            is_safe, safety_message = self.guardrail_service.pre_check(query)
            pipeline_log["pre_guardrail_status"] = safety_message
            
            if not is_safe:
                return self._create_error_response(
                    "Query blocked by safety filters", 
                    pipeline_log, 
                    user_session
                )
            
            # Step 2: PII Protection
            pipeline_log["steps"].append("2. PII masking")
            masked_query, pii_mapping = self.pii_protector.mask_pii(query)
            pipeline_log["masked_query"] = masked_query
            pipeline_log["pii_entities_found"] = len(pii_mapping)
            
            # Step 3: Intent Classification
            pipeline_log["steps"].append("3. Intent classification")
            classification = self.intent_classifier.classify_intent(masked_query)
            pipeline_log["intent_classification"] = classification
            
            # Step 4: Query Execution
            pipeline_log["steps"].append("4. Query execution")
            execution_result = self._execute_query(classification, masked_query)
            pipeline_log["execution_result"] = execution_result
            
            # Step 5: Generate Response
            pipeline_log["steps"].append("5. Response generation")
            response = self._generate_response(
                classification, 
                execution_result, 
                query, 
                pipeline_log["language"]
            )
            
            # Step 6: Post-guardrails check
            pipeline_log["steps"].append("6. Post-guardrails check")
            is_response_safe, response_safety = self.guardrail_service.post_check(response, query)
            pipeline_log["post_guardrail_status"] = response_safety
            
            if not is_response_safe:
                response = "I cannot provide this information due to safety policies."
            
            # Step 7: PII Restoration (selective)
            pipeline_log["steps"].append("7. PII restoration")
            final_response = self._restore_safe_pii(response, pii_mapping, classification)
            
            # Create final result
            result = {
                "original_query": query,
                "intent": classification.get("intent"),
                "masked_query": masked_query,
                "execution_details": execution_result,
                "guardrail_status": "SAFE" if is_safe and is_response_safe else "BLOCKED",
                "final_response": final_response,
                "pipeline_log": pipeline_log,
                "timestamp": pipeline_log["timestamp"],
                "execution_time_ms": getattr(self, 'execution_time_ms', 0)
            }
            
            # Log query
            Utils.log_query(Config.DATABASE_PATH, {
                "original_query": query,
                "masked_query": masked_query,
                "intent": classification.get("intent"),
                "pipeline_log": pipeline_log,
                "final_response": final_response,
                "user_session": user_session,
                "execution_time_ms": result.get("execution_time_ms", 0)
            })
            
            # Update query history
            self._update_query_history(query, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return self._create_error_response(
                f"Processing failed: {str(e)}", 
                pipeline_log, 
                user_session
            )
    
    def _execute_query(self, classification: Dict[str, Any], masked_query: str) -> Dict[str, Any]:
        """Execute query based on classified intent"""
        
        intent = classification.get("intent")
        
        try:
            if intent == "exact_lookup":
                return self._handle_exact_lookup(classification, masked_query)
            elif intent == "aggregate":
                return self._handle_aggregate_query(classification)
            elif intent == "semantic":
                return self._handle_semantic_query(masked_query)
            else:
                return {"error": f"Unknown intent: {intent}"}
                
        except Exception as e:
            logger.error(f"Query execution failed for intent {intent}: {e}")
            return {"error": f"Execution failed: {str(e)}"}
    
    def _handle_exact_lookup(self, classification: Dict[str, Any], query: str) -> Dict[str, Any]:
        """Handle exact lookup queries"""
        
        results = self.rag_system.exact_lookup(classification, query)
        
        return {
            "type": "exact_lookup",
            "results": results,
            "count": len(results),
            "query_method": "exact_match_with_fuzzy_fallback"
        }
    
    def _handle_aggregate_query(self, classification: Dict[str, Any]) -> Dict[str, Any]:
        """Handle aggregation queries"""
        
        result = self.rag_system.aggregate_lookup(classification)
        
        return {
            "type": "aggregate",
            "aggregation_result": result,
            "operation": classification.get("operation"),
            "target_column": classification.get("target_column"),
            "filters": classification.get("filters", [])
        }
    
    def _handle_semantic_query(self, query: str) -> Dict[str, Any]:
        """Handle semantic queries using RAG"""
        
        # Get relevant documents
        search_results = self.rag_system.semantic_search(query, top_k=5)
        
        # Extract context for LLM
        context = self._extract_context_from_search(search_results)
        
        # Generate response using LLM with context
        llm_response = self._generate_semantic_response(query, context)
        
        return {
            "type": "semantic", 
            "search_results": search_results,
            "context_used": context,
            "llm_response": llm_response,
            "retrieval_method": "hybrid_faiss_semantic"
        }
    
    def _extract_context_from_search(self, search_results: List[Dict[str, Any]]) -> str:
        """Extract context from search results for LLM"""
        
        contexts = []
        for result in search_results:
            if result.get("score", 0) > 0.6:  # Only high-relevance results
                doc = result.get("document", {})
                text = doc.get("text", "")
                contexts.append(text[:200])  # Truncate for token limits
        
        return "\n\n".join(contexts[:3])  # Max 3 contexts
    
    def _generate_semantic_response(self, query: str, context: str) -> str:
        """Generate response using Google Gemini with retrieved context"""
        
        try:
            return self.rag_system.generate_semantic_response(query, context)
        except Exception as e:
            logger.error(f"Semantic response generation failed: {e}")
            return "I apologize, but I couldn't process your query at this time."
    
    def _generate_response(self, classification: Dict[str, Any], execution_result: Dict[str, Any], 
                          original_query: str, language: str = "en") -> str:
        """Generate human-readable response based on execution results"""
        
        intent = classification.get("intent")
        
        try:
            if intent == "exact_lookup":
                return self._format_exact_lookup_response(execution_result)
            elif intent == "aggregate":
                return self._format_aggregate_response(execution_result)
            elif intent == "semantic":
                return self._format_semantic_response(execution_result)
            else:
                return "I couldn't understand your query. Please try rephrasing it."
                
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "I apologize, but I couldn't generate a response for your query."
    
    def _format_exact_lookup_response(self, execution_result: Dict[str, Any]) -> str:
        """Format exact lookup response"""
        
        results = execution_result.get("results", [])
        
        if not results:
            return "No matching records found for your query."
        
        if len(results) == 1:
            record = results[0]
            name = record.get("Full_Name") or record.get("name", "Unknown")
            balance = record.get("balance", "N/A")
            return f"Customer {name} has a balance of ₹{balance:,}" if isinstance(balance, (int, float)) else f"Found record for {name}."
        else:
            return f"Found {len(results)} matching records. Here are the details for the top matches."
    
    def _format_aggregate_response(self, execution_result: Dict[str, Any]) -> str:
        """Format aggregate response"""
        
        agg_result = execution_result.get("aggregation_result", {})
        
        if "error" in agg_result:
            return f"I couldn't perform the calculation: {agg_result['error']}"
        
        operation = agg_result.get("operation")
        value = agg_result.get("value")
        count = agg_result.get("count", 0)
        column = agg_result.get("column", "")
        
        if operation == "sum":
            return f"The total {column} is ₹{value:,.2f} across {count} records."
        elif operation == "avg":
            return f"The average {column} is ₹{value:,.2f} across {count} records."
        elif operation == "count":
            return f"There are {value} records matching your criteria."
        elif operation == "min":
            return f"The minimum {column} is ₹{value:,.2f} from {count} records."
        elif operation == "max":
            return f"The maximum {column} is ₹{value:,.2f} from {count} records."
        elif operation == "top":
            records = agg_result.get("records", [])
            if records:
                top_list = ", ".join([f"{r.get('Full_Name', 'Unknown')}: ₹{r.get(column, 0):,.2f}" for r in records[:3]])
                return f"Top {column} values: {top_list}"
        
        return f"Calculation completed: {value}"
    
    def _format_semantic_response(self, execution_result: Dict[str, Any]) -> str:
        """Format semantic response"""
        
        llm_response = execution_result.get("llm_response", "")
        search_results = execution_result.get("search_results", [])
        
        if llm_response:
            return llm_response
        
        if search_results:
            return "I found some relevant information in our database, but couldn't generate a specific answer. Please try a more specific question."
        
        return "I don't have information available to answer your question. Please contact customer service for assistance."
    
    def _restore_safe_pii(self, response: str, pii_mapping: Dict[str, str], 
                         classification: Dict[str, Any]) -> str:
        """Selectively restore PII that's safe to show"""
        
        try:
            # Only restore PII for certain intents and approved fields
            intent = classification.get("intent")
            
            if intent in ["exact_lookup", "aggregate"]:
                for placeholder, original_value in pii_mapping.items():
                    # Check if this type of PII is safe to restore
                    if self._is_safe_to_restore(placeholder):
                        response = response.replace(placeholder, original_value)
            
            return response
            
        except Exception as e:
            logger.error(f"PII restoration failed: {e}")
            return response
    
    def _is_safe_to_restore(self, placeholder: str) -> bool:
        """Check if PII placeholder is safe to restore in response"""
        
        # Allow names and basic info, block sensitive data
        safe_types = ["PERSON", "EMAIL_ADDRESS"]
        blocked_types = ["CREDIT_CARD", "IBAN_CODE", "US_SSN", "IN_PAN", "IN_AADHAAR"]
        
        for safe_type in safe_types:
            if safe_type in placeholder:
                return True
        
        for blocked_type in blocked_types:
            if blocked_type in placeholder:
                return False
        
        return False
    
    def _create_error_response(self, error_message: str, pipeline_log: Dict[str, Any], 
                             user_session: Optional[str]) -> Dict[str, Any]:
        """Create standardized error response"""
        
        return {
            "original_query": pipeline_log.get("original_query", ""),
            "intent": "error",
            "masked_query": "",
            "execution_details": {"error": error_message},
            "guardrail_status": "BLOCKED",
            "final_response": "I cannot process this query due to safety or policy restrictions.",
            "pipeline_log": pipeline_log,
            "timestamp": datetime.now().isoformat(),
            "execution_time_ms": 0
        }
    
    def _update_query_history(self, query: str, result: Dict[str, Any]):
        """Update query history for context in future queries"""
        
        history_entry = {
            "query": query,
            "intent": result.get("intent"),
            "timestamp": result.get("timestamp"),
            "response": result.get("final_response"),
            "embedding": None  # Would store query embedding for similarity matching
        }
        
        # Keep last 10 queries for context
        self.query_history.append(history_entry)
        if len(self.query_history) > 10:
            self.query_history.pop(0)
    
    def get_query_history(self, user_session: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get query history for a user session"""
        
        try:
            import sqlite3
            conn = sqlite3.connect(Config.DATABASE_PATH)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT timestamp, original_query, intent, final_response, execution_time_ms
                FROM query_history 
                WHERE user_session = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (user_session, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            history = []
            for row in rows:
                history.append({
                    "timestamp": row[0],
                    "query": row[1],
                    "intent": row[2], 
                    "response": row[3],
                    "execution_time_ms": row[4]
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to fetch query history: {e}")
            return []

def main():
    """Test the Banking AI Agent"""
    
    agent = BankingAIAgent()
    
    # Test queries
    test_queries = [
        "What is the sum of balances for Siya Salvi and Anya Chana?",
        "Show me the balance of John Doe",
        "What is the average balance of all customers?",
        "Tell me about banking policies",
        "Count how many customers have balance above 100000"
    ]
    
    print("Testing Banking AI Agent\n" + "="*50)
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        print("-" * 30)
        
        result = agent.process_query(query)
        
        print(f"Intent: {result.get('intent')}")
        print(f"Response: {result.get('final_response')}")
        print(f"Execution Time: {result.get('execution_time_ms', 0):.2f}ms")
        
        if result.get('intent') != 'semantic':
            print(f"Pipeline Details: {json.dumps(result.get('execution_details', {}), indent=2)}")

if __name__ == "__main__":
    main()

    
    