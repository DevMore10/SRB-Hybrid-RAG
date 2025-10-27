"""
Generation module for LLM-based response generation.
"""

from generation.llm_client import GeminiClient
from generation.context_builder import ContextBuilder
from generation.prompts import (
    SYSTEM_PROMPT,
    format_user_prompt,
    format_streaming_prompt,
    get_specialized_prompt
)
from generation.explainability import (
    ExplainabilityTracker,
    ExplainableRAGResult,
    RetrievalExplanation,
    ConfidenceScores,
    SourceAttribution
)

__all__ = [
    "GeminiClient",
    "ContextBuilder",
    "SYSTEM_PROMPT",
    "format_user_prompt",
    "format_streaming_prompt",
    "get_specialized_prompt",
    "ExplainabilityTracker",
    "ExplainableRAGResult",
    "RetrievalExplanation",
    "ConfidenceScores",
    "SourceAttribution"
]
