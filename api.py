import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
import uvicorn
import json
from datetime import datetime
import logging

from app import BankingAIAgent
from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Banking AI Agent API",
    description="Production-ready Banking AI Agent with privacy preservation and explainability",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Global agent instance
agent = None

# Pydantic models
class QueryRequest(BaseModel):
    query: str = Field(..., max_length=Config.MAX_QUERY_LENGTH, description="User query")
    user_session: Optional[str] = Field(None, description="User session ID")
    include_debug: Optional[bool] = Field(False, description="Include debug information")

class QueryResponse(BaseModel):
    original_query: str
    intent: str
    masked_query: str
    execution_details: Dict[str, Any]
    guardrail_status: str
    final_response: str
    timestamp: str
    execution_time_ms: float
    pipeline_log: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    components: Dict[str, str]

class HistoryResponse(BaseModel):
    queries: List[Dict[str, Any]]
    total_count: int
    session: str

# Dependency functions
async def get_agent():
    """Get the global agent instance"""
    global agent
    if agent is None:
        agent = BankingAIAgent()
    return agent

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify API token (simplified for demo)"""
    # In production, implement proper JWT/OAuth verification
    token = credentials.credentials
    if token != "demo_token_12345":  # Replace with proper token validation
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return token

# API Endpoints

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "Banking AI Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    
    try:
        agent_instance = await get_agent()
        
        # Check components
        components = {
            "agent": "healthy" if agent_instance else "unhealthy",
            "rag_system": "healthy" if agent_instance and agent_instance.rag_system else "unhealthy",
            "intent_classifier": "healthy" if agent_instance and agent_instance.intent_classifier else "unhealthy",
            "guardrails": "healthy" if agent_instance and agent_instance.guardrail_service else "unhealthy"
        }
        
        overall_status = "healthy" if all(status == "healthy" for status in components.values()) else "degraded"
        
        return HealthResponse(
            status=overall_status,
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            components=components
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            timestamp=datetime.now().isoformat(),
            version="1.0.0", 
            components={"error": str(e)}
        )

@app.post("/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
    agent_instance: BankingAIAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Process a banking query"""
    
    try:
        # Process query
        result = agent_instance.process_query(
            query=request.query,
            user_session=request.user_session
        )
        
        # Prepare response
        response = QueryResponse(
            original_query=result["original_query"],
            intent=result["intent"],
            masked_query=result["masked_query"],
            execution_details=result["execution_details"],
            guardrail_status=result["guardrail_status"],
            final_response=result["final_response"],
            timestamp=result["timestamp"],
            execution_time_ms=result.get("execution_time_ms", 0)
        )
        
        # Include debug info if requested
        if request.include_debug:
            response.pipeline_log = result.get("pipeline_log")
        
        # Log metrics in background
        background_tasks.add_task(
            log_query_metrics,
            result["intent"],
            result.get("execution_time_ms", 0),
            result["guardrail_status"]
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")

@app.get("/history/{session_id}", response_model=HistoryResponse)
async def get_query_history(
    session_id: str,
    limit: int = 10,
    agent_instance: BankingAIAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Get query history for a session"""
    
    try:
        history = agent_instance.get_query_history(session_id, limit)
        
        return HistoryResponse(
            queries=history,
            total_count=len(history),
            session=session_id
        )
        
    except Exception as e:
        logger.error(f"History retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"History retrieval failed: {str(e)}")

@app.post("/admin/rebuild-index")
async def rebuild_index(
    agent_instance: BankingAIAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Rebuild FAISS index (admin endpoint)"""
    
    try:
        agent_instance.rag_system.build_index()
        return {"status": "success", "message": "FAISS index rebuilt successfully"}
        
    except Exception as e:
        logger.error(f"Index rebuild failed: {e}")
        raise HTTPException(status_code=500, detail=f"Index rebuild failed: {str(e)}")

@app.get("/admin/stats")
async def get_stats(
    agent_instance: BankingAIAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Get system statistics (admin endpoint)"""
    
    try:
        # Get basic stats
        history = agent_instance.get_query_history("all", limit=1000)  # Get all recent
        
        intent_counts = {}
        total_time = 0
        for query in history:
            intent = query.get("intent", "unknown")
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
            total_time += query.get("execution_time_ms", 0)
        
        avg_time = total_time / max(len(history), 1)
        
        stats = {
            "total_queries": len(history),
            "average_response_time_ms": avg_time,
            "intent_distribution": intent_counts,
            "index_size": agent_instance.rag_system.index.ntotal if agent_instance.rag_system.index else 0,
            "csv_records": len(agent_instance.rag_system.df) if agent_instance.rag_system.df is not None else 0
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Stats retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"Stats retrieval failed: {str(e)}")

# Background tasks
async def log_query_metrics(intent: str, execution_time: float, guardrail_status: str):
    """Log query metrics for monitoring"""
    try:
        # In production, send to monitoring system (Prometheus, DataDog, etc.)
        logger.info(f"Query metrics - Intent: {intent}, Time: {execution_time}ms, Status: {guardrail_status}")
    except Exception as e:
        logger.error(f"Metrics logging failed: {e}")

# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return {
        "error": exc.detail,
        "status_code": exc.status_code,
        "timestamp": datetime.now().isoformat()
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize the agent on startup"""
    global agent
    try:
        logger.info("Initializing Banking AI Agent...")
        agent = BankingAIAgent()
        logger.info("Banking AI Agent initialized successfully")
    except Exception as e:
        logger.error(f"Agent initialization failed: {e}")
        # Continue startup even if agent fails to initialize

# Main function
def main():
    """Run the API server"""
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()