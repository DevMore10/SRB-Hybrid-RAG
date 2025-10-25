"""
Setup Qdrant collections for SRB RAG system.

This script initializes the Qdrant vector database with proper collections
and schemas. Run this before ingesting data.

Usage:
    python scripts/setup_qdrant.py [--recreate]

Options:
    --recreate: Delete existing collections and create fresh ones
"""

import sys
import os
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv

from storage.qdrant_client import QdrantManager


def main():
    """Setup Qdrant collections"""
    parser = argparse.ArgumentParser(description="Setup Qdrant vector database")
    parser.add_argument("--recreate", action="store_true", help="Recreate collections if they exist")
    args = parser.parse_args()

    logger.info("=" * 80)
    logger.info("QDRANT SETUP")
    logger.info("=" * 80)

    # Load environment
    load_dotenv()
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_key = os.getenv("QDRANT_API_KEY")

    if not qdrant_url:
        logger.error("❌ QDRANT_URL not found in .env")
        return 1

    logger.info(f"Qdrant URL: {qdrant_url}")
    logger.info(f"Using API key: {'Yes' if qdrant_key else 'No (local)'}")

    # Initialize client
    try:
        qdrant = QdrantManager(
            url=qdrant_url,
            api_key=qdrant_key,
            vector_size=1024  # voyage-3-large
        )
        logger.info("✓ Connected to Qdrant")
    except Exception as e:
        logger.error(f"❌ Failed to connect to Qdrant: {e}")
        return 1

    # Create collections
    logger.info("\nCreating collections...")
    if args.recreate:
        logger.warning("⚠️  Recreate mode: Existing collections will be deleted!")

    try:
        qdrant.create_collections(recreate=args.recreate)
        logger.info("✓ Collections created successfully")
    except Exception as e:
        logger.error(f"❌ Failed to create collections: {e}")
        return 1

    # Verify collections
    logger.info("\n" + "=" * 80)
    logger.info("COLLECTION VERIFICATION")
    logger.info("=" * 80)

    stats = qdrant.get_collection_stats()

    for collection_name, info in stats.items():
        logger.info(f"\n{collection_name}:")
        if 'error' in info:
            logger.error(f"  ❌ Error: {info['error']}")
        else:
            logger.info(f"  ✓ Status: {info['status']}")
            logger.info(f"  ✓ Points: {info['points_count']}")
            logger.info(f"  ✓ Vectors: {info['vectors_count']}")
            logger.info(f"  ✓ Indexed: {info['indexed_vectors_count']}")

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("✅ QDRANT SETUP COMPLETE!")
    logger.info("=" * 80)

    logger.info("\nCollections ready:")
    logger.info(f"  • {qdrant.COLLECTION_TABLES} (course tables)")
    logger.info(f"  • {qdrant.COLLECTION_TEXT} (text chunks)")

    logger.info("\nNext steps:")
    logger.info("  1. Run: python scripts/ingest_srb.py --sample")
    logger.info("  2. Test ingestion with sample data (10 pages)")
    logger.info("  3. Run: python scripts/ingest_srb.py")
    logger.info("  4. Ingest full document (121 pages)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
