"""
Qdrant Client for SRB vector storage.

Manages two collections:
1. srb_course_tables - Course structure tables with program metadata
2. srb_text_chunks - Text content with classification

Features:
- Collection creation with proper schemas
- Batch upserting with metadata
- Search with filters
- Hybrid search support
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchRequest,
)
from loguru import logger

from ingestion.embedder import EmbeddedChunk


class QdrantManager:
    """
    Manage Qdrant vector database for SRB content.

    Collections:
    - srb_course_tables: Course structure tables
    - srb_text_chunks: Text content
    """

    # Collection names
    COLLECTION_TABLES = "srb_course_tables"
    COLLECTION_TEXT = "srb_text_chunks"

    def __init__(
        self,
        url: str,
        api_key: Optional[str] = None,
        vector_size: int = 1024  # voyage-3-large dimension
    ):
        """
        Initialize Qdrant client.

        Args:
            url: Qdrant server URL
            api_key: Optional API key for cloud deployment
            vector_size: Embedding dimension (default: 1024 for voyage-3-large)
        """
        self.client = QdrantClient(
            url=url,
            api_key=api_key,
            timeout=60
        )
        self.vector_size = vector_size

        logger.info(f"QdrantManager initialized: url={url}, vector_size={vector_size}")

    def create_collections(self, recreate: bool = False):
        """
        Create both collections with proper schemas.

        Args:
            recreate: If True, delete and recreate existing collections
        """
        logger.info("Creating Qdrant collections...")

        # Table collection
        self._create_collection(
            collection_name=self.COLLECTION_TABLES,
            recreate=recreate
        )

        # Text collection
        self._create_collection(
            collection_name=self.COLLECTION_TEXT,
            recreate=recreate
        )

        logger.info("✓ Collections created successfully")

    def _create_collection(self, collection_name: str, recreate: bool = False):
        """Create or recreate a single collection"""

        # Check if exists
        collections = self.client.get_collections().collections
        exists = any(c.name == collection_name for c in collections)

        if exists:
            if recreate:
                logger.info(f"Deleting existing collection: {collection_name}")
                self.client.delete_collection(collection_name)
            else:
                logger.info(f"Collection already exists: {collection_name}")
                return

        # Create collection
        logger.info(f"Creating collection: {collection_name}")
        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=self.vector_size,
                distance=Distance.COSINE
            )
        )

        logger.info(f"✓ Created: {collection_name}")

    def upsert_table_chunks(
        self,
        embedded_chunks: List[EmbeddedChunk],
        batch_size: int = 100
    ):
        """
        Upsert table chunks to srb_course_tables collection.

        Args:
            embedded_chunks: List of EmbeddedChunk with table data
            batch_size: Batch size for upserting
        """
        logger.info(f"Upserting {len(embedded_chunks)} table chunks to {self.COLLECTION_TABLES}...")

        points = []
        for chunk in embedded_chunks:
            # Create point with metadata
            point = PointStruct(
                id=hash(chunk.chunk_id) % (2**63),  # Convert string ID to int
                vector=chunk.embedding,
                payload={
                    'chunk_id': chunk.chunk_id,
                    'content': chunk.content,
                    'chunk_type': 'table',
                    'page_number': chunk.metadata.get('page_number'),
                    'program': chunk.metadata.get('program'),
                    'program_type': chunk.metadata.get('program_type'),
                    'semester': chunk.metadata.get('semester'),
                    'batch': chunk.metadata.get('batch'),
                    'year': chunk.metadata.get('year'),
                    'academic_year': chunk.metadata.get('academic_year'),
                    'total_credits': chunk.metadata.get('total_credits'),
                    'course_count': chunk.metadata.get('course_count'),
                    'has_electives': chunk.metadata.get('has_electives'),
                    'courses': chunk.metadata.get('courses', [])
                }
            )
            points.append(point)

        # Upsert in batches
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            self.client.upsert(
                collection_name=self.COLLECTION_TABLES,
                points=batch
            )

        logger.info(f"✓ Upserted {len(points)} table chunks")

    def upsert_text_chunks(
        self,
        embedded_chunks: List[EmbeddedChunk],
        batch_size: int = 100
    ):
        """
        Upsert text chunks to srb_text_chunks collection.

        Args:
            embedded_chunks: List of EmbeddedChunk with text data
            batch_size: Batch size for upserting
        """
        logger.info(f"Upserting {len(embedded_chunks)} text chunks to {self.COLLECTION_TEXT}...")

        points = []
        for chunk in embedded_chunks:
            # Create point with metadata
            point = PointStruct(
                id=hash(chunk.chunk_id) % (2**63),  # Convert string ID to int
                vector=chunk.embedding,
                payload={
                    'chunk_id': chunk.chunk_id,
                    'content': chunk.content,
                    'chunk_type': chunk.metadata.get('chunk_type', 'general'),
                    'page_number': chunk.metadata.get('page_number'),
                    'section': chunk.metadata.get('section'),
                    'has_table_reference': chunk.metadata.get('has_table_reference', False)
                }
            )
            points.append(point)

        # Upsert in batches
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            self.client.upsert(
                collection_name=self.COLLECTION_TEXT,
                points=batch
            )

        logger.info(f"✓ Upserted {len(points)} text chunks")

    def search_tables(
        self,
        query_vector: List[float],
        limit: int = 10,
        program_type: Optional[str] = None,
        semester: Optional[str] = None,
        program: Optional[str] = None
    ) -> List[Dict]:
        """
        Search table chunks with optional filters.

        Args:
            query_vector: Query embedding
            limit: Number of results
            program_type: Filter by program type (e.g., "B Tech")
            semester: Filter by semester (e.g., "Semester I")
            program: Filter by program name

        Returns:
            List of search results with scores
        """
        # Build filter
        conditions = []
        if program_type:
            conditions.append(
                FieldCondition(key="program_type", match=MatchValue(value=program_type))
            )
        if semester:
            conditions.append(
                FieldCondition(key="semester", match=MatchValue(value=semester))
            )
        if program:
            conditions.append(
                FieldCondition(key="program", match=MatchValue(value=program))
            )

        query_filter = Filter(must=conditions) if conditions else None

        # Search
        results = self.client.search(
            collection_name=self.COLLECTION_TABLES,
            query_vector=query_vector,
            limit=limit,
            query_filter=query_filter
        )

        return [
            {
                'chunk_id': hit.payload.get('chunk_id'),
                'content': hit.payload.get('content'),
                'score': hit.score,
                'metadata': {
                    'page_number': hit.payload.get('page_number'),
                    'program': hit.payload.get('program'),
                    'semester': hit.payload.get('semester'),
                    'courses': hit.payload.get('courses', [])
                }
            }
            for hit in results
        ]

    def search_text(
        self,
        query_vector: List[float],
        limit: int = 5,
        chunk_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Search text chunks with optional filters.

        Args:
            query_vector: Query embedding
            limit: Number of results
            chunk_type: Filter by type (policy, guideline, procedure, general)

        Returns:
            List of search results with scores
        """
        # Build filter
        query_filter = None
        if chunk_type:
            query_filter = Filter(
                must=[
                    FieldCondition(key="chunk_type", match=MatchValue(value=chunk_type))
                ]
            )

        # Search
        results = self.client.search(
            collection_name=self.COLLECTION_TEXT,
            query_vector=query_vector,
            limit=limit,
            query_filter=query_filter
        )

        return [
            {
                'chunk_id': hit.payload.get('chunk_id'),
                'content': hit.payload.get('content'),
                'score': hit.score,
                'metadata': {
                    'page_number': hit.payload.get('page_number'),
                    'chunk_type': hit.payload.get('chunk_type'),
                    'section': hit.payload.get('section')
                }
            }
            for hit in results
        ]

    def get_collection_stats(self) -> Dict:
        """Get statistics for all collections"""
        stats = {}

        for collection_name in [self.COLLECTION_TABLES, self.COLLECTION_TEXT]:
            try:
                info = self.client.get_collection(collection_name)
                stats[collection_name] = {
                    'points_count': info.points_count,
                    'vectors_count': info.vectors_count,
                    'indexed_vectors_count': info.indexed_vectors_count,
                    'status': info.status
                }
            except Exception as e:
                stats[collection_name] = {'error': str(e)}

        return stats

    def delete_collections(self):
        """Delete all collections (use with caution!)"""
        logger.warning("Deleting all collections...")

        for collection_name in [self.COLLECTION_TABLES, self.COLLECTION_TEXT]:
            try:
                self.client.delete_collection(collection_name)
                logger.info(f"✓ Deleted: {collection_name}")
            except Exception as e:
                logger.warning(f"Could not delete {collection_name}: {e}")
