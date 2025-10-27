"""
State definitions for LangGraph RAG orchestration.
"""

from typing import List, Dict, Any, Optional, Annotated
from typing_extensions import TypedDict
from dataclasses import dataclass
import operator


@dataclass
class Message:
    """Chat message"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None


class SRBRAGState(TypedDict):
    """
    State for SRB RAG workflow.

    This tracks the complete conversation and processing state.
    """
    # Input
    query: str  # Current user query
    chat_history: Annotated[List[Message], operator.add]  # Conversation history (accumulated)

    # Query Processing
    query_intent: Optional[str]  # "course", "policy", "prerequisite", "general"
    entities: Optional[Dict[str, Any]]  # Extracted entities (course codes, etc.)
    needs_context: bool  # Whether we need previous context

    # Retrieval
    retrieved_chunks: Optional[List[Any]]  # Initial retrieval results
    reranked_chunks: Optional[List[Any]]  # After reranking
    context: Optional[str]  # Formatted context for LLM

    # Generation
    answer: Optional[str]  # Final answer
    confidence: Optional[Dict[str, float]]  # Confidence scores
    sources: Optional[List[Dict]]  # Source attributions

    # Control Flow
    retry_count: int  # Number of retries
    needs_clarification: bool  # Whether to ask user for clarification
    clarification_question: Optional[str]  # Question to ask user
    should_continue: bool  # Whether to continue processing

    # Explainability
    decision_log: Annotated[List[str], operator.add]  # Decision path (accumulated)
    retrieval_strategy: Optional[str]  # "vector", "graph", "hybrid"
    why_strategy: Optional[str]  # Explanation for strategy choice


def create_initial_state(query: str, chat_history: Optional[List[Message]] = None) -> SRBRAGState:
    """
    Create initial state for a new query.

    Args:
        query: User's question
        chat_history: Previous conversation history

    Returns:
        Initial SRBRAGState
    """
    return SRBRAGState(
        # Input
        query=query,
        chat_history=chat_history or [],

        # Query Processing
        query_intent=None,
        entities=None,
        needs_context=False,

        # Retrieval
        retrieved_chunks=None,
        reranked_chunks=None,
        context=None,

        # Generation
        answer=None,
        confidence=None,
        sources=None,

        # Control Flow
        retry_count=0,
        needs_clarification=False,
        clarification_question=None,
        should_continue=True,

        # Explainability
        decision_log=[],
        retrieval_strategy=None,
        why_strategy=None
    )


def add_decision(state: SRBRAGState, decision: str) -> SRBRAGState:
    """Helper to add a decision to the log"""
    return {
        **state,
        "decision_log": state.get("decision_log", []) + [decision]
    }


def add_message(state: SRBRAGState, role: str, content: str) -> SRBRAGState:
    """Helper to add a message to chat history"""
    message = Message(role=role, content=content)
    return {
        **state,
        "chat_history": state.get("chat_history", []) + [message]
    }
