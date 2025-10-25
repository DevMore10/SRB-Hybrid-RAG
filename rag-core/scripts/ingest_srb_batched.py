"""
Batched SRB ingestion pipeline with checkpointing.

This version processes pages in smaller batches to prevent memory issues
and crashes. Progress is saved between batches so ingestion can resume.

Pipeline:
1. Parse SRB.json with LlamaIndex parser
2. Process in batches of 20 pages
3. Chunk content (tables + text)
4. Embed chunks with Voyage AI
5. Store in Qdrant vector database
6. Save checkpoint and clear memory

Usage:
    python scripts/ingest_srb_batched.py [--recreate] [--batch-size 20] [--resume]

Options:
    --recreate: Delete and recreate Qdrant collections
    --batch-size: Pages per batch (default: 20)
    --resume: Resume from last checkpoint
"""

import sys
import os
import argparse
import json
from pathlib import Path
from typing import List, Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv

from ingestion.llamaindex_parser import LlamaIndexParser, PageContent
from ingestion.chunker import SmartChunker
from ingestion.embedder import VoyageEmbedder
from storage.qdrant_client import QdrantManager


class CheckpointManager:
    """Manages ingestion checkpoints for resumable processing"""

    def __init__(self, checkpoint_path: str = "d:/SRB/data/cache/ingestion_checkpoint.json"):
        self.checkpoint_path = checkpoint_path
        Path(checkpoint_path).parent.mkdir(parents=True, exist_ok=True)

    def save(self, last_page: int, total_pages: int, stats: Dict[str, int]):
        """Save checkpoint"""
        checkpoint = {
            'last_page': last_page,
            'total_pages': total_pages,
            'stats': stats
        }
        with open(self.checkpoint_path, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        logger.info(f"💾 Checkpoint saved: page {last_page}/{total_pages}")

    def load(self) -> Dict[str, Any]:
        """Load checkpoint if exists"""
        if os.path.exists(self.checkpoint_path):
            with open(self.checkpoint_path, 'r') as f:
                return json.load(f)
        return None

    def clear(self):
        """Clear checkpoint"""
        if os.path.exists(self.checkpoint_path):
            os.remove(self.checkpoint_path)
        logger.info("🗑️  Checkpoint cleared")


def process_batch(
    pages: List[PageContent],
    chunker: SmartChunker,
    embedder: VoyageEmbedder,
    qdrant: QdrantManager,
    batch_num: int,
    total_batches: int
) -> Dict[str, int]:
    """Process a single batch of pages"""

    logger.info(f"\n{'='*60}")
    logger.info(f"BATCH {batch_num}/{total_batches} - Processing {len(pages)} pages")
    logger.info(f"{'='*60}")

    # Step 1: Chunk content
    logger.info("📄 Chunking content...")
    table_chunks, text_chunks = chunker.chunk_document(pages)
    logger.info(f"  ✓ {len(table_chunks)} table chunks")
    logger.info(f"  ✓ {len(text_chunks)} text chunks")

    # Step 2: Embed chunks
    logger.info("🔢 Embedding chunks...")
    embedded_tables, embedded_texts = embedder.embed_chunks(
        table_chunks,
        text_chunks,
        show_progress=True
    )
    logger.info(f"  ✓ Embedded {len(embedded_tables)} tables")
    logger.info(f"  ✓ Embedded {len(embedded_texts)} texts")

    # Save cache after each batch
    embedder.save_cache()

    # Step 3: Store in Qdrant
    logger.info("💾 Storing in Qdrant...")
    if embedded_tables:
        qdrant.upsert_table_chunks(embedded_tables, batch_size=50)
    if embedded_texts:
        qdrant.upsert_text_chunks(embedded_texts, batch_size=50)
    logger.info(f"  ✓ Stored {len(embedded_tables) + len(embedded_texts)} chunks")

    return {
        'tables': len(embedded_tables),
        'texts': len(embedded_texts),
        'total': len(embedded_tables) + len(embedded_texts)
    }


def main():
    """Run batched ingestion pipeline"""
    # Parse arguments
    parser = argparse.ArgumentParser(description="Batched SRB ingestion with checkpointing")
    parser.add_argument("--recreate", action="store_true", help="Recreate Qdrant collections")
    parser.add_argument("--batch-size", type=int, default=20, help="Pages per batch (default: 20)")
    parser.add_argument("--resume", action="store_true", help="Resume from last checkpoint")
    args = parser.parse_args()

    logger.info("=" * 80)
    logger.info("SRB BATCHED INGESTION PIPELINE")
    logger.info("=" * 80)
    logger.info(f"Batch size: {args.batch_size} pages")

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_key = os.getenv("QDRANT_API_KEY")

    if not voyage_key:
        logger.error("❌ VOYAGE_API_KEY not found in .env")
        return 1

    logger.info("✓ Environment loaded")

    # Initialize checkpoint manager
    checkpoint_mgr = CheckpointManager()

    # Check for existing checkpoint
    start_page = 0
    cumulative_stats = {'tables': 0, 'texts': 0, 'total': 0}

    if args.resume:
        checkpoint = checkpoint_mgr.load()
        if checkpoint:
            start_page = checkpoint['last_page']
            cumulative_stats = checkpoint['stats']
            logger.info(f"📌 Resuming from page {start_page}")
            logger.info(f"   Previous progress: {cumulative_stats['total']} chunks")
        else:
            logger.warning("⚠️  No checkpoint found, starting from beginning")
    else:
        checkpoint_mgr.clear()

    # STEP 1: Parse SRB.json
    logger.info("\n" + "=" * 80)
    logger.info("PARSING SRB.json")
    logger.info("=" * 80)

    json_path = "d:/SRB/data/processed/SRB.json"
    parser_obj = LlamaIndexParser(json_path)
    all_pages = parser_obj.parse()
    total_pages = len(all_pages)

    logger.info(f"✓ Loaded {total_pages} pages")

    # Initialize components
    chunker = SmartChunker(
        text_chunk_size=800,
        text_chunk_overlap=150
    )

    embedder = VoyageEmbedder(
        api_key=voyage_key,
        model="voyage-3-large",
        batch_size=64,  # Reduced from 128 for less memory
        cache_dir="d:/SRB/data/cache"
    )

    qdrant = QdrantManager(
        url=qdrant_url,
        api_key=qdrant_key,
        vector_size=1024
    )

    # Create collections (only on first run or if recreate flag)
    if start_page == 0 or args.recreate:
        logger.info("\n📦 Creating Qdrant collections...")
        qdrant.create_collections(recreate=args.recreate)

    # Process in batches
    batch_size = args.batch_size
    total_batches = (total_pages - start_page + batch_size - 1) // batch_size
    current_batch = 1

    logger.info(f"\n🔄 Processing {total_pages - start_page} pages in {total_batches} batches")

    for i in range(start_page, total_pages, batch_size):
        end_idx = min(i + batch_size, total_pages)
        batch_pages = all_pages[i:end_idx]

        try:
            # Process batch
            batch_stats = process_batch(
                batch_pages,
                chunker,
                embedder,
                qdrant,
                current_batch,
                total_batches
            )

            # Update cumulative stats
            cumulative_stats['tables'] += batch_stats['tables']
            cumulative_stats['texts'] += batch_stats['texts']
            cumulative_stats['total'] += batch_stats['total']

            # Save checkpoint
            checkpoint_mgr.save(end_idx, total_pages, cumulative_stats)

            logger.info(f"✅ Batch {current_batch}/{total_batches} complete")
            logger.info(f"   Progress: {end_idx}/{total_pages} pages ({end_idx*100//total_pages}%)")
            logger.info(f"   Cumulative: {cumulative_stats['total']} chunks stored")

            current_batch += 1

        except Exception as e:
            logger.error(f"❌ Error processing batch {current_batch}: {e}")
            logger.error(f"   Checkpoint saved at page {i}")
            logger.error(f"   Run with --resume to continue from this point")
            return 1

    # Clear checkpoint on successful completion
    checkpoint_mgr.clear()

    # Get final stats
    logger.info("\n" + "=" * 80)
    logger.info("COLLECTION STATISTICS")
    logger.info("=" * 80)

    stats = qdrant.get_collection_stats()
    for collection_name, info in stats.items():
        logger.info(f"\n{collection_name}:")
        if 'error' in info:
            logger.error(f"  Error: {info['error']}")
        else:
            logger.info(f"  Points: {info['points_count']}")
            logger.info(f"  Vectors: {info['vectors_count']}")
            logger.info(f"  Indexed: {info['indexed_vectors_count']}")
            logger.info(f"  Status: {info['status']}")

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("✅ INGESTION COMPLETE!")
    logger.info("=" * 80)

    logger.info(f"\nSummary:")
    logger.info(f"  Pages processed: {total_pages}")
    logger.info(f"  Batches: {total_batches}")
    logger.info(f"  Table chunks: {cumulative_stats['tables']}")
    logger.info(f"  Text chunks: {cumulative_stats['texts']}")
    logger.info(f"  Total vectors: {cumulative_stats['total']}")

    logger.info("\n🎉 Vector database ready for queries!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
