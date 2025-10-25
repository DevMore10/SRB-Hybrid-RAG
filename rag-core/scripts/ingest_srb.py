"""
End-to-end SRB ingestion pipeline.

Pipeline:
1. Parse SRB.json with LlamaIndex parser
2. Chunk content (tables + text)
3. Embed chunks with Voyage AI
4. Store in Qdrant vector database

Usage:
    python scripts/ingest_srb.py [--recreate] [--sample]

Options:
    --recreate: Delete and recreate Qdrant collections
    --sample: Process only first 10 pages (for testing)
"""

import sys
import os
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv

from ingestion.llamaindex_parser import LlamaIndexParser
from ingestion.chunker import SmartChunker
from ingestion.embedder import VoyageEmbedder
from storage.qdrant_client import QdrantManager


def main():
    """Run end-to-end ingestion pipeline"""
    # Parse arguments
    parser = argparse.ArgumentParser(description="Ingest SRB document into vector database")
    parser.add_argument("--recreate", action="store_true", help="Recreate Qdrant collections")
    parser.add_argument("--sample", action="store_true", help="Process only first 10 pages (testing)")
    args = parser.parse_args()

    logger.info("=" * 80)
    logger.info("SRB INGESTION PIPELINE")
    logger.info("=" * 80)

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_key = os.getenv("QDRANT_API_KEY")

    if not voyage_key:
        logger.error("❌ VOYAGE_API_KEY not found in .env")
        return 1

    logger.info("✓ Environment loaded")

    # STEP 1: Parse SRB.json
    logger.info("\n" + "=" * 80)
    logger.info("STEP 1: PARSING SRB.json")
    logger.info("=" * 80)

    json_path = "d:/SRB/data/processed/SRB.json"
    parser_obj = LlamaIndexParser(json_path)
    pages = parser_obj.parse()

    if args.sample:
        logger.info(f"📝 Sample mode: Using first 10 pages only")
        pages = pages[:10]

    logger.info(f"✓ Parsed {len(pages)} pages")

    # STEP 2: Chunk content
    logger.info("\n" + "=" * 80)
    logger.info("STEP 2: CHUNKING CONTENT")
    logger.info("=" * 80)

    chunker = SmartChunker(
        text_chunk_size=800,
        text_chunk_overlap=150
    )

    table_chunks, text_chunks = chunker.chunk_document(pages)

    logger.info(f"✓ Created {len(table_chunks)} table chunks")
    logger.info(f"✓ Created {len(text_chunks)} text chunks")
    logger.info(f"✓ Total chunks: {len(table_chunks) + len(text_chunks)}")

    # STEP 3: Embed chunks
    logger.info("\n" + "=" * 80)
    logger.info("STEP 3: EMBEDDING CHUNKS")
    logger.info("=" * 80)

    embedder = VoyageEmbedder(
        api_key=voyage_key,
        model="voyage-3-large",
        batch_size=128,
        cache_dir="d:/SRB/data/cache"
    )

    logger.info("Embedding chunks (this may take 5-10 minutes)...")
    embedded_tables, embedded_texts = embedder.embed_chunks(
        table_chunks,
        text_chunks,
        show_progress=True
    )

    logger.info(f"✓ Embedded {len(embedded_tables)} table chunks")
    logger.info(f"✓ Embedded {len(embedded_texts)} text chunks")

    # Save cache
    embedder.save_cache()
    logger.info(f"✓ Cache saved")

    # STEP 4: Store in Qdrant
    logger.info("\n" + "=" * 80)
    logger.info("STEP 4: STORING IN QDRANT")
    logger.info("=" * 80)

    qdrant = QdrantManager(
        url=qdrant_url,
        api_key=qdrant_key,
        vector_size=1024
    )

    # Create collections
    qdrant.create_collections(recreate=args.recreate)

    # Upsert table chunks
    logger.info(f"\nUpserting table chunks...")
    qdrant.upsert_table_chunks(embedded_tables, batch_size=100)

    # Upsert text chunks
    logger.info(f"\nUpserting text chunks...")
    qdrant.upsert_text_chunks(embedded_texts, batch_size=100)

    # Get stats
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
    logger.info(f"  Pages processed: {len(pages)}")
    logger.info(f"  Table chunks: {len(embedded_tables)}")
    logger.info(f"  Text chunks: {len(embedded_texts)}")
    logger.info(f"  Total vectors: {len(embedded_tables) + len(embedded_texts)}")
    logger.info(f"  Collections: {len(stats)}")

    if args.sample:
        logger.info(f"\n⚠️  Sample mode was used - only {len(pages)} pages processed")
        logger.info(f"   Run without --sample flag to process full document (121 pages)")

    logger.info("\n🎉 Vector database ready for queries!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
