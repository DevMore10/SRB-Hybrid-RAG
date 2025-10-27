"""
Pydantic models for API request/response validation.
"""

from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime


class QueryRequest(BaseModel):
    """Single query request"""
    query: str = Field(..., min_length=1, max_length=500, description="User's question")
    include_sources: bool = Field(default=True, description="Include source attribution")
    include_confidence: bool = Field(default=True, description="Include confidence scores")
    include_decision_log: bool = Field(default=False, description="Include decision path (for debugging)")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is the attendance requirement?",
                "include_sources": True,
                "include_confidence": True,
                "include_decision_log": False
            }
        }


class ChatMessage(BaseModel):
    """Single message in chat history"""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: Optional[str] = Field(default=None, description="Message timestamp")


class ChatRequest(BaseModel):
    """Conversational query request"""
    session_id: Optional[str] = Field(default=None, description="Session ID for conversation continuity")
    query: str = Field(..., min_length=1, max_length=500, description="User's question")
    include_sources: bool = Field(default=True, description="Include source attribution")
    include_confidence: bool = Field(default=True, description="Include confidence scores")
    reset_conversation: bool = Field(default=False, description="Reset conversation history")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "user123",
                "query": "Tell me more about exceptions to that policy",
                "include_sources": True,
                "include_confidence": True,
                "reset_conversation": False
            }
        }


class SourceAttribution(BaseModel):
    """Source attribution for answer"""
    index: int
    source_type: str  # "vector" or "graph"
    database: str  # "Qdrant Vector Database" or "Neo4j Knowledge Graph"
    page: Optional[int] = None
    score: float


class ConfidenceScores(BaseModel):
    """Confidence scoring breakdown"""
    retrieval_quality: float = Field(..., ge=0, le=1, description="Quality of retrieved chunks (0-1)")
    answer_grounding: float = Field(..., ge=0, le=1, description="How well answer is grounded in sources (0-1)")
    citation_coverage: float = Field(..., ge=0, le=1, description="Percentage of sentences with citations (0-1)")
    overall: float = Field(..., ge=0, le=1, description="Overall confidence score (0-1)")


class QueryResponse(BaseModel):
    """Response for single query"""
    answer: str = Field(..., description="Generated answer")
    confidence: Optional[ConfidenceScores] = Field(default=None, description="Confidence scores")
    sources: Optional[List[SourceAttribution]] = Field(default=None, description="Source attribution")
    retrieval_strategy: Optional[str] = Field(default=None, description="Strategy used (vector/graph/hybrid)")
    why_strategy: Optional[str] = Field(default=None, description="Reason for strategy choice")
    decision_log: Optional[List[str]] = Field(default=None, description="Decision path (debugging)")
    processing_time_ms: Optional[int] = Field(default=None, description="Total processing time in milliseconds")


class ChatResponse(BaseModel):
    """Response for conversational query"""
    session_id: str = Field(..., description="Session ID for this conversation")
    answer: str = Field(..., description="Generated answer")
    confidence: Optional[ConfidenceScores] = Field(default=None, description="Confidence scores")
    sources: Optional[List[SourceAttribution]] = Field(default=None, description="Source attribution")
    retrieval_strategy: Optional[str] = Field(default=None, description="Strategy used (vector/graph/hybrid)")
    why_strategy: Optional[str] = Field(default=None, description="Reason for strategy choice")
    conversation_history: Optional[List[ChatMessage]] = Field(default=None, description="Full conversation history")
    processing_time_ms: Optional[int] = Field(default=None, description="Total processing time in milliseconds")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: str = Field(..., description="Current timestamp")
    components: Dict[str, str] = Field(..., description="Component health status")


class StatsResponse(BaseModel):
    """System statistics response"""
    knowledge_graph: Dict[str, Any] = Field(..., description="Neo4j graph statistics")
    vector_database: Dict[str, Any] = Field(..., description="Qdrant database statistics")
    uptime_seconds: float = Field(..., description="Server uptime in seconds")


class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Detailed error information")
    timestamp: str = Field(..., description="Error timestamp")
