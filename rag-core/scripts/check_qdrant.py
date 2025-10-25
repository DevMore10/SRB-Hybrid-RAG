"""
Check Qdrant collections status (read-only).
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv
from qdrant_client import QdrantClient


def main():
    """Check Qdrant status"""
    logger.info("=" * 80)
    logger.info("QDRANT STATUS CHECK")
    logger.info("=" * 80)

    # Load environment
    load_dotenv()
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_key = os.getenv("QDRANT_API_KEY")

    logger.info(f"Qdrant URL: {qdrant_url}")

    # Initialize client
    try:
        client = QdrantClient(url=qdrant_url, api_key=qdrant_key, timeout=60)
        logger.info("✓ Connected to Qdrant")
    except Exception as e:
        logger.error(f"❌ Failed to connect: {e}")
        return 1

    # List collections
    try:
        collections = client.get_collections()
        logger.info(f"\n✓ Found {len(collections.collections)} collections:")

        for collection in collections.collections:
            logger.info(f"\n  Collection: {collection.name}")

            # Get detailed info
            try:
                info = client.get_collection(collection.name)
                logger.info(f"    Points: {info.points_count}")
                logger.info(f"    Vectors: {info.vectors_count}")
                logger.info(f"    Status: {info.status}")
                logger.info(f"    Vector size: {info.config.params.vectors.size}")
                logger.info(f"    Distance: {info.config.params.vectors.distance}")
            except Exception as e:
                logger.warning(f"    Could not get details: {e}")

    except Exception as e:
        logger.error(f"❌ Failed to list collections: {e}")
        return 1

    logger.info("\n" + "=" * 80)
    logger.info("✅ CHECK COMPLETE")
    logger.info("=" * 80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
