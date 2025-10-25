"""
Voyage Embedder for SRB content.

Embeds chunks using Voyage AI's voyage-3-large model:
- Dimension: 1024
- Context: 32k tokens
- Rate Limit: 300 RPM (free tier)
- Batch processing: Max 128 texts per request

Features:
- Batch embedding with progress tracking
- Exponential backoff retry logic
- Rate limit handling
- Caching to avoid re-embedding
"""

import time
import hashlib
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import json

import voyageai
from loguru import logger
from tqdm import tqdm
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from ingestion.chunker import TableChunk, TextChunk


@dataclass
class EmbeddedChunk:
    """Chunk with its embedding vector"""
    chunk_id: str
    chunk_type: str  # "table" | "text"
    content: str
    embedding: List[float]
    metadata: Dict


class VoyageEmbedder:
    """
    Embed chunks using Voyage AI voyage-3-large model.

    Features:
    - Batch processing (max 128 texts per request)
    - Retry logic with exponential backoff
    - Rate limit handling (300 RPM)
    - Progress tracking with tqdm
    - Optional caching
    """

    def __init__(
        self,
        api_key: str,
        model: str = "voyage-3-large",
        batch_size: int = 128,
        cache_dir: Optional[str] = None
    ):
        """
        Initialize embedder.

        Args:
            api_key: Voyage AI API key
            model: Model name (default: voyage-3-large)
            batch_size: Texts per batch (max 128)
            cache_dir: Optional directory for caching embeddings
        """
        self.client = voyageai.Client(api_key=api_key)
        self.model = model
        self.batch_size = min(batch_size, 128)  # Voyage limit
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.cache: Dict[str, List[float]] = {}

        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._load_cache()

        logger.info(f"VoyageEmbedder initialized: model={model}, batch_size={batch_size}")

    def embed_chunks(
        self,
        table_chunks: List[TableChunk],
        text_chunks: List[TextChunk],
        show_progress: bool = True
    ) -> Tuple[List[EmbeddedChunk], List[EmbeddedChunk]]:
        """
        Embed all chunks.

        Args:
            table_chunks: List of TableChunk
            text_chunks: List of TextChunk
            show_progress: Show progress bar

        Returns:
            Tuple of (embedded_table_chunks, embedded_text_chunks)
        """
        logger.info(f"Embedding {len(table_chunks)} table chunks and {len(text_chunks)} text chunks...")

        # Embed table chunks
        embedded_tables = self._embed_chunk_list(
            table_chunks,
            chunk_type="table",
            show_progress=show_progress,
            desc="Embedding tables"
        )

        # Embed text chunks
        embedded_texts = self._embed_chunk_list(
            text_chunks,
            chunk_type="text",
            show_progress=show_progress,
            desc="Embedding text"
        )

        logger.info(f"Embedding complete: {len(embedded_tables)} tables, {len(embedded_texts)} texts")

        return embedded_tables, embedded_texts

    def _embed_chunk_list(
        self,
        chunks: List,
        chunk_type: str,
        show_progress: bool = True,
        desc: str = "Embedding"
    ) -> List[EmbeddedChunk]:
        """
        Embed a list of chunks (either TableChunk or TextChunk).

        Args:
            chunks: List of chunks to embed
            chunk_type: "table" or "text"
            show_progress: Show progress bar
            desc: Progress bar description

        Returns:
            List of EmbeddedChunk
        """
        embedded_chunks = []

        # Process in batches
        total_batches = (len(chunks) + self.batch_size - 1) // self.batch_size

        iterator = range(0, len(chunks), self.batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc=desc)

        for batch_num, i in enumerate(iterator):
            batch = chunks[i:i + self.batch_size]

            # Rate limiting: Wait BEFORE each request (not just after)
            # Free tier: 3 RPM = need 20+ seconds between requests
            # Wait 40 seconds before each batch to stay well under limit
            if batch_num > 0:  # Don't wait before first batch
                logger.info(f"Waiting 40 seconds for rate limit compliance...")
                time.sleep(40)

            # Extract content
            batch_contents = [chunk.content for chunk in batch]

            # Get embeddings (with retry logic)
            embeddings = self._embed_batch_with_retry(batch_contents)

            # Create EmbeddedChunk objects
            for chunk, embedding in zip(batch, embeddings):
                # Extract metadata based on chunk type
                if chunk_type == "table":
                    metadata = {
                        'type': 'table',
                        'page_number': chunk.page_number,
                        'program': chunk.program,
                        'program_type': chunk.program_type,
                        'semester': chunk.semester,
                        'batch': chunk.batch,
                        'year': chunk.year,
                        'academic_year': chunk.academic_year,
                        'total_credits': chunk.total_credits,
                        'course_count': chunk.course_count,
                        'has_electives': chunk.has_electives,
                        'courses': chunk.courses
                    }
                else:  # text
                    metadata = {
                        'type': 'text',
                        'page_number': chunk.page_number,
                        'chunk_type': chunk.chunk_type,
                        'section': chunk.section,
                        'has_table_reference': chunk.has_table_reference
                    }

                embedded_chunk = EmbeddedChunk(
                    chunk_id=chunk.chunk_id,
                    chunk_type=chunk_type,
                    content=chunk.content,
                    embedding=embedding,
                    metadata=metadata
                )

                embedded_chunks.append(embedded_chunk)

        return embedded_chunks

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=60, max=120),
        retry=retry_if_exception_type((Exception,))
    )
    def _embed_batch_with_retry(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a batch of texts with retry logic.

        Args:
            texts: List of text strings to embed

        Returns:
            List of embedding vectors

        Raises:
            Exception: If all retries fail
        """
        # Check cache first
        cached_embeddings = []
        uncached_texts = []
        uncached_indices = []

        for i, text in enumerate(texts):
            cache_key = self._get_cache_key(text)
            if cache_key in self.cache:
                cached_embeddings.append((i, self.cache[cache_key]))
            else:
                uncached_texts.append(text)
                uncached_indices.append(i)

        # If all cached, return immediately
        if not uncached_texts:
            return [emb for _, emb in sorted(cached_embeddings)]

        # Embed uncached texts
        try:
            logger.debug(f"Embedding batch of {len(uncached_texts)} texts (model={self.model})")

            result = self.client.embed(
                texts=uncached_texts,
                model=self.model,
                input_type="document"
            )

            new_embeddings = result.embeddings

            # Cache new embeddings
            for text, embedding in zip(uncached_texts, new_embeddings):
                cache_key = self._get_cache_key(text)
                self.cache[cache_key] = embedding

            # Combine cached and new embeddings in original order
            all_embeddings = [None] * len(texts)

            # Place cached embeddings
            for idx, emb in cached_embeddings:
                all_embeddings[idx] = emb

            # Place new embeddings
            for idx, emb in zip(uncached_indices, new_embeddings):
                all_embeddings[idx] = emb

            return all_embeddings

        except Exception as e:
            logger.error(f"Error embedding batch: {e}")
            raise

    def _get_cache_key(self, text: str) -> str:
        """Generate cache key from text content"""
        return hashlib.md5(text.encode()).hexdigest()

    def _load_cache(self):
        """Load embeddings from cache directory"""
        if not self.cache_dir:
            return

        cache_file = self.cache_dir / "embeddings_cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    self.cache = json.load(f)
                logger.info(f"Loaded {len(self.cache)} embeddings from cache")
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
                self.cache = {}

    def save_cache(self):
        """Save embeddings to cache directory"""
        if not self.cache_dir:
            return

        cache_file = self.cache_dir / "embeddings_cache.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(self.cache, f)
            logger.info(f"Saved {len(self.cache)} embeddings to cache")
        except Exception as e:
            logger.error(f"Failed to save cache: {e}")

    def get_stats(self) -> Dict:
        """Get embedding statistics"""
        return {
            'model': self.model,
            'batch_size': self.batch_size,
            'cache_size': len(self.cache),
            'cache_enabled': self.cache_dir is not None
        }
