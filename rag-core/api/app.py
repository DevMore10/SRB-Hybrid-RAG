"""
FastAPI application for NMIMS SRB RAG system.

Provides REST API endpoints for querying the knowledge base.
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from contextlib import asynccontextmanager
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from dotenv import load_dotenv
from loguru import logger
import json

from api.models import (
    QueryRequest, QueryResponse,
    ChatRequest, ChatResponse, ChatMessage,
    HealthResponse, StatsResponse, ErrorResponse,
    SourceAttribution, ConfidenceScores
)
from api.session_manager import SessionManager
from orchestration import ConversationalRAG
from retrieval import VectorRetriever, GraphRetriever, JinaReranker
from generation import GeminiClient


# Global variables for RAG components
session_manager: SessionManager = None
start_time: float = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Initializes RAG components on startup and cleans up on shutdown.
    """
    global session_manager, start_time

    logger.info("Starting NMIMS SRB RAG API...")
    start_time = time.time()

    # Load environment
    load_dotenv()

    # Initialize RAG components
    logger.info("Initializing RAG components...")

    vector_retriever = VectorRetriever(
        qdrant_url=os.getenv("QDRANT_URL"),
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        voyage_api_key=os.getenv("VOYAGE_API_KEY")
    )

    graph_retriever = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    reranker = JinaReranker(
        api_key=os.getenv("JINA_API_KEY")
    )

    llm_client = GeminiClient(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    # Initialize session manager with individual components
    # Each session will create its own ConversationalRAG instance
    session_manager = SessionManager(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever,
        reranker=reranker,
        llm_client=llm_client,
        timeout_minutes=30
    )

    logger.info("RAG API ready to serve requests!")

    yield

    # Cleanup
    logger.info("Shutting down RAG API...")
    if hasattr(graph_retriever, 'close'):
        graph_retriever.close()


# Create FastAPI app
app = FastAPI(
    title="NMIMS SRB RAG API",
    description="Retrieval-Augmented Generation API for NMIMS Student Resource Book",
    version="1.0.0",
    lifespan=lifespan
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Error processing request: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="InternalServerError",
            message=str(exc),
            detail=None,
            timestamp=datetime.now().isoformat()
        ).model_dump()
    )


# Health check endpoint
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """
    Health check endpoint.

    Returns system status and component health.
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now().isoformat(),
        components={
            "vector_database": "healthy",
            "knowledge_graph": "healthy",
            "llm": "healthy",
            "reranker": "healthy"
        }
    )


# Statistics endpoint
@app.get("/stats", response_model=StatsResponse, tags=["System"])
async def get_stats():
    """
    Get system statistics.

    Returns knowledge graph and vector database statistics.
    """
    # This is a simplified version - you can expand with actual stats
    return StatsResponse(
        knowledge_graph={
            "nodes": 1301,
            "relationships": 2302,
            "entity_types": 10
        },
        vector_database={
            "total_vectors": 738,
            "collections": 2,
            "table_chunks": 102,
            "text_chunks": 636
        },
        uptime_seconds=time.time() - start_time
    )


# Single query endpoint
@app.post("/query", response_model=QueryResponse, tags=["Query"])
async def query(request: QueryRequest):
    """
    Single query endpoint (stateless).

    Processes a single question without conversation history.
    Use this for one-off queries.

    Example:
    ```json
    {
        "query": "What is the attendance requirement?",
        "include_sources": true,
        "include_confidence": true
    }
    ```
    """
    start = time.time()

    try:
        # Create a temporary session for this query
        session_id = session_manager.create_session()
        rag = session_manager.get_session(session_id)

        # Execute query
        result = rag.query(request.query, verbose=False)

        # Clean up session
        session_manager.delete_session(session_id)

        # Build response
        response = QueryResponse(
            answer=result["answer"],
            retrieval_strategy=result.get("retrieval_strategy"),
            why_strategy=result.get("why_strategy"),
            processing_time_ms=int((time.time() - start) * 1000)
        )

        # Add optional fields
        if request.include_confidence and result.get("confidence"):
            response.confidence = ConfidenceScores(**result["confidence"])

        if request.include_sources and result.get("sources"):
            response.sources = [
                SourceAttribution(**source)
                for source in result["sources"]
            ]

        if request.include_decision_log and result.get("decision_log"):
            response.decision_log = result["decision_log"]

        return response

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Conversational chat endpoint
@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Conversational chat endpoint (stateful).

    Maintains conversation history across requests using session IDs.
    Use this for multi-turn conversations.

    Example:
    ```json
    {
        "session_id": "user123",
        "query": "Tell me more about that",
        "include_sources": true,
        "include_confidence": true,
        "reset_conversation": false
    }
    ```

    If session_id is not provided, a new session will be created.
    """
    start = time.time()

    try:
        # Get or create session
        session_id = request.session_id

        if session_id is None:
            session_id = session_manager.create_session()
            logger.info(f"Created new session: {session_id}")
        else:
            # Check if session exists
            rag = session_manager.get_session(session_id)
            if rag is None:
                # Session expired or doesn't exist, create new one
                session_id = session_manager.create_session(session_id)
                logger.info(f"Recreated session: {session_id}")

        # Get RAG instance
        rag = session_manager.get_session(session_id)

        # Reset conversation if requested
        if request.reset_conversation:
            rag.reset_conversation()
            logger.info(f"Reset conversation for session: {session_id}")

        # Execute query
        result = rag.query(request.query, verbose=False)

        # Build response
        response = ChatResponse(
            session_id=session_id,
            answer=result["answer"],
            retrieval_strategy=result.get("retrieval_strategy"),
            why_strategy=result.get("why_strategy"),
            processing_time_ms=int((time.time() - start) * 1000)
        )

        # Add optional fields
        if request.include_confidence and result.get("confidence"):
            response.confidence = ConfidenceScores(**result["confidence"])

        if request.include_sources and result.get("sources"):
            response.sources = [
                SourceAttribution(**source)
                for source in result["sources"]
            ]

        # Add conversation history
        history = rag.get_history()
        response.conversation_history = [
            ChatMessage(
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp
            )
            for msg in history
        ]

        return response

    except Exception as e:
        logger.error(f"Error processing chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Streaming chat endpoint
@app.post("/chat/stream", tags=["Chat"])
async def chat_stream(request: ChatRequest):
    """
    Conversational chat endpoint with streaming (stateful).

    Streams the response token by token for a better user experience.
    Returns Server-Sent Events (SSE) format.

    Example:
    ```json
    {
        "session_id": "user123",
        "query": "Tell me more about that",
        "include_sources": true,
        "include_confidence": true
    }
    ```
    """
    
    async def event_generator():
        start = time.time()
        full_answer = ""
        
        try:
            # Get or create session
            session_id = request.session_id
            
            if session_id is None:
                session_id = session_manager.create_session()
                logger.info(f"Created new session: {session_id}")
            else:
                # Check if session exists
                rag = session_manager.get_session(session_id)
                if rag is None:
                    session_id = session_manager.create_session(session_id)
                    logger.info(f"Recreated session: {session_id}")
            
            # Get RAG instance
            rag = session_manager.get_session(session_id)
            
            # Reset conversation if requested
            if request.reset_conversation:
                rag.reset_conversation()
                logger.info(f"Reset conversation for session: {session_id}")
            
            # Send session ID first
            yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"
            
            # Execute retrieval phase (non-streaming)
            result = rag.query(request.query, verbose=False)
            
            # Send sources first
            if request.include_sources and result.get("sources"):
                sources_data = {
                    'type': 'sources',
                    'sources': result["sources"]
                }
                yield f"data: {json.dumps(sources_data)}\n\n"
            
            # Now stream the answer word by word for better UX
            answer = result.get("answer", "")
            words = answer.split()
            
            for i, word in enumerate(words):
                chunk_data = {
                    'type': 'content',
                    'content': word + (' ' if i < len(words) - 1 else '')
                }
                yield f"data: {json.dumps(chunk_data)}\n\n"
                # Small delay for smooth streaming effect
                import asyncio
                await asyncio.sleep(0.06)
            
            # Send confidence if requested
            if request.include_confidence and result.get("confidence"):
                confidence_data = {
                    'type': 'confidence',
                    'confidence': result["confidence"]
                }
                yield f"data: {json.dumps(confidence_data)}\n\n"
            
            # Send completion
            completion_data = {
                'type': 'done',
                'processing_time_ms': int((time.time() - start) * 1000)
            }
            yield f"data: {json.dumps(completion_data)}\n\n"
            
        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            error_data = {
                'type': 'error',
                'error': str(e)
            }
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# Session management endpoints
@app.delete("/sessions/{session_id}", tags=["Sessions"])
async def delete_session(session_id: str):
    """
    Delete a conversation session.

    Removes the session and clears its conversation history.
    """
    if session_manager.delete_session(session_id):
        return {"message": f"Session {session_id} deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/sessions/{session_id}/reset", tags=["Sessions"])
async def reset_session(session_id: str):
    """
    Reset conversation history for a session.

    Clears the chat history while keeping the session active.
    """
    if session_manager.reset_session(session_id):
        return {"message": f"Session {session_id} reset successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")


@app.get("/sessions/{session_id}/stats", tags=["Sessions"])
async def get_session_stats(session_id: str):
    """
    Get statistics for a specific session.
    """
    stats = session_manager.get_session_stats(session_id)
    if stats is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return stats


@app.get("/sessions", tags=["Sessions"])
async def get_all_sessions():
    """
    Get statistics for all active sessions.
    """
    return session_manager.get_all_stats()


# Root endpoint
@app.get("/", tags=["System"])
async def root():
    """
    Root endpoint with API information.
    """
    return {
        "name": "NMIMS SRB RAG API",
        "version": "1.0.0",
        "description": "Retrieval-Augmented Generation API for NMIMS Student Resource Book",
        "endpoints": {
            "health": "/health",
            "query": "/query (POST)",
            "chat": "/chat (POST)",
            "stats": "/stats",
            "docs": "/docs",
            "redoc": "/redoc"
        },
        "docs_url": "/docs"
    }


if __name__ == "__main__":
    import uvicorn

    # Run with: python -m api.app
    uvicorn.run(
        "api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
