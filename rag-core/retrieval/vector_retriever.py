"""
Vector Retriever using Qdrant for semantic search.

Searches the vector database for semantically similar chunks using cosine similarity.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
import voyageai


@dataclass
class RetrievalResult:
    """Single retrieval result"""
    chunk_id: str
    content: str
    score: float
    metadata: Dict[str, Any]
    source: str = "vector"  # "vector" or "graph"


class VectorRetriever:
    """
    Retrieves semantically similar chunks from Qdrant vector database.

    Features:
    - Semantic search using Voyage embeddings
    - Metadata filtering (program, semester, etc.)
    - Separate table and text search
    - Configurable top-k results
    """

    def __init__(
        self,
        qdrant_url: str,
        qdrant_api_key: str,
        voyage_api_key: str,
        voyage_model: str = "voyage-3-large"
    ):
        """
        Initialize vector retriever.

        Args:
            qdrant_url: Qdrant cloud URL
            qdrant_api_key: Qdrant API key
            voyage_api_key: Voyage AI API key for query embedding
            voyage_model: Voyage model name
        """
        self.qdrant = QdrantClient(
            url=qdrant_url,
            api_key=qdrant_api_key
        )

        self.voyage = voyageai.Client(api_key=voyage_api_key)
        self.voyage_model = voyage_model

        self.table_collection = "srb_course_tables"
        self.text_collection = "srb_text_chunks"

        logger.info(f"VectorRetriever initialized with Qdrant and {voyage_model}")

    def _embed_query(self, query: str) -> List[float]:
        """
        Embed query using Voyage AI.

        Args:
            query: User query text

        Returns:
            Query embedding vector
        """
        result = self.voyage.embed(
            texts=[query],
            model=self.voyage_model,
            input_type="query"  # Important: query type for retrieval!
        )
        return result.embeddings[0]

    def search_tables(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[RetrievalResult]:
        """
        Search for relevant course tables.

        Args:
            query: User query
            top_k: Number of results to return
            filters: Optional metadata filters (program, semester, etc.)

        Returns:
            List of table retrieval results
        """
        # Embed query
        query_vector = self._embed_query(query)

        # Build filter if provided
        qdrant_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            if conditions:
                qdrant_filter = Filter(must=conditions)

        # Search
        results = self.qdrant.search(
            collection_name=self.table_collection,
            query_vector=query_vector,
            limit=top_k,
            query_filter=qdrant_filter
        )

        # Convert to RetrievalResult
        return [
            RetrievalResult(
                chunk_id=hit.payload.get('chunk_id', ''),
                content=hit.payload.get('content', ''),
                score=hit.score,
                metadata=hit.payload,
                source="vector_table"
            )
            for hit in results
        ]

    def search_text(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[RetrievalResult]:
        """
        Search for relevant text chunks.

        Args:
            query: User query
            top_k: Number of results to return
            filters: Optional metadata filters (chunk_type, section, etc.)

        Returns:
            List of text retrieval results
        """
        # Embed query
        query_vector = self._embed_query(query)

        # Build filter if provided
        qdrant_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            if conditions:
                qdrant_filter = Filter(must=conditions)

        # Search
        results = self.qdrant.search(
            collection_name=self.text_collection,
            query_vector=query_vector,
            limit=top_k,
            query_filter=qdrant_filter
        )

        # Convert to RetrievalResult
        return [
            RetrievalResult(
                chunk_id=hit.payload.get('chunk_id', ''),
                content=hit.payload.get('content', ''),
                score=hit.score,
                metadata=hit.payload,
                source="vector_text"
            )
            for hit in results
        ]

    def search_hybrid(
        self,
        query: str,
        top_k_tables: int = 3,
        top_k_text: int = 7,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[RetrievalResult]:
        """
        Search both tables and text, combine results.

        Args:
            query: User query
            top_k_tables: Number of table results
            top_k_text: Number of text results
            filters: Optional metadata filters

        Returns:
            Combined and sorted retrieval results
        """
        table_results = self.search_tables(query, top_k_tables, filters)
        text_results = self.search_text(query, top_k_text, filters)

        # Combine and sort by score
        all_results = table_results + text_results
        all_results.sort(key=lambda x: x.score, reverse=True)

        return all_results
