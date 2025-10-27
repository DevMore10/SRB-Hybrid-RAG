"""
Reranker using Jina AI for final result ordering.

Reranks initial retrieval results for better precision.
"""

from typing import List, Optional
from loguru import logger
import requests

from retrieval.vector_retriever import RetrievalResult


class JinaReranker:
    """
    Reranks retrieval results using Jina AI reranker.

    Features:
    - Cross-encoder reranking for better precision
    - Supports multilingual reranking
    - Final ordering before presenting to LLM
    """

    def __init__(
        self,
        api_key: str,
        model: str = "jina-reranker-v2-base-multilingual"
    ):
        """
        Initialize Jina reranker.

        Args:
            api_key: Jina AI API key
            model: Jina reranker model name
        """
        self.api_key = api_key
        self.model = model
        self.api_url = "https://api.jina.ai/v1/rerank"

        logger.info(f"JinaReranker initialized with {model}")

    def rerank(
        self,
        query: str,
        results: List[RetrievalResult],
        top_k: Optional[int] = None
    ) -> List[RetrievalResult]:
        """
        Rerank results using Jina cross-encoder.

        Args:
            query: User query
            results: Initial retrieval results
            top_k: Number of top results to return (default: all)

        Returns:
            Reranked results
        """
        if not results:
            return []

        # Prepare documents for reranking
        documents = [result.content for result in results]

        # Call Jina API
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "query": query,
            "documents": documents,
            "top_n": top_k if top_k else len(documents)
        }

        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()

            rerank_data = response.json()

            # Map reranked indices back to results
            reranked = []
            for item in rerank_data["results"]:
                idx = item["index"]
                score = item["relevance_score"]

                # Update result with new reranker score
                result = results[idx]
                result.score = score
                result.metadata["original_score"] = result.score
                result.metadata["rerank_score"] = score

                reranked.append(result)

            logger.info(f"Reranked {len(results)} -> {len(reranked)} results")
            return reranked

        except requests.exceptions.RequestException as e:
            logger.error(f"Jina reranker API error: {e}")
            # Fallback: return original results
            logger.warning("Falling back to original ranking")
            return results[:top_k] if top_k else results

    def rerank_with_threshold(
        self,
        query: str,
        results: List[RetrievalResult],
        threshold: float = 0.5,
        top_k: Optional[int] = None
    ) -> List[RetrievalResult]:
        """
        Rerank and filter by relevance threshold.

        Args:
            query: User query
            results: Initial retrieval results
            threshold: Minimum relevance score (0-1)
            top_k: Maximum number of results

        Returns:
            Reranked and filtered results
        """
        reranked = self.rerank(query, results, top_k=None)

        # Filter by threshold
        filtered = [r for r in reranked if r.score >= threshold]

        logger.info(f"Filtered by threshold {threshold}: {len(reranked)} -> {len(filtered)} results")

        # Apply top_k if specified
        if top_k:
            filtered = filtered[:top_k]

        return filtered


class SimpleReranker:
    """
    Simple rule-based reranker (fallback if Jina is unavailable).

    Uses heuristics like source type, metadata, and keyword matching.
    """

    def __init__(self):
        logger.info("SimpleReranker initialized (fallback)")

    def rerank(
        self,
        query: str,
        results: List[RetrievalResult],
        top_k: Optional[int] = None
    ) -> List[RetrievalResult]:
        """
        Rerank using simple heuristics.

        Args:
            query: User query
            results: Initial retrieval results
            top_k: Number of top results

        Returns:
            Reranked results
        """
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        # Boost scores based on heuristics
        for result in results:
            boost = 1.0

            # Boost graph results (more structured)
            if result.source == "graph":
                boost *= 1.2

            # Boost tables for structured queries
            if "table" in result.source.lower():
                if any(word in query_lower for word in ["course", "prerequisite", "schedule", "credit"]):
                    boost *= 1.15

            # Boost by keyword overlap
            content_lower = result.content.lower()
            content_terms = set(content_lower.split()[:100])  # First 100 words
            overlap = len(query_terms & content_terms)
            keyword_boost = 1 + (overlap * 0.05)  # 5% boost per matching term

            boost *= keyword_boost

            # Apply boost
            result.score *= boost
            result.metadata["rerank_boost"] = boost

        # Sort by boosted score
        results.sort(key=lambda x: x.score, reverse=True)

        logger.info(f"Simple reranked {len(results)} results")

        return results[:top_k] if top_k else results
