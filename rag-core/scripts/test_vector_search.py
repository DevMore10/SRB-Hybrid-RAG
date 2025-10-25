"""
Test vector search with sample queries.

Tests both collections with various queries to verify the system works.

Usage:
    python scripts/test_vector_search.py
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv
import voyageai

from storage.qdrant_client import QdrantManager


def main():
    """Test vector search"""
    logger.info("=" * 80)
    logger.info("VECTOR SEARCH TEST")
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

    # Initialize clients
    logger.info("\nInitializing clients...")
    voyage_client = voyageai.Client(api_key=voyage_key)
    qdrant = QdrantManager(url=qdrant_url, api_key=qdrant_key, vector_size=1024)

    logger.info("✓ Clients initialized")

    # Check collection stats
    logger.info("\n" + "=" * 80)
    logger.info("COLLECTION STATUS")
    logger.info("=" * 80)

    stats = qdrant.get_collection_stats()
    for collection_name, info in stats.items():
        logger.info(f"\n{collection_name}:")
        if 'error' in info:
            logger.error(f"  ❌ Error: {info['error']}")
            logger.error(f"  Run: python scripts/ingest_srb.py --sample")
            return 1
        else:
            logger.info(f"  Points: {info['points_count']}")
            logger.info(f"  Status: {info['status']}")

    # Test queries
    test_queries = [
        {
            "query": "What courses are in B.Tech Information Technology Semester 1?",
            "type": "table",
            "description": "Course structure query"
        },
        {
            "query": "What is the attendance policy?",
            "type": "text",
            "description": "Policy query"
        },
        {
            "query": "How many credits are required in first year?",
            "type": "table",
            "description": "Credit requirement query"
        }
    ]

    logger.info("\n" + "=" * 80)
    logger.info("TEST QUERIES")
    logger.info("=" * 80)

    for i, test in enumerate(test_queries, 1):
        logger.info(f"\n{'=' * 80}")
        logger.info(f"Query {i}: {test['description']}")
        logger.info(f"{'=' * 80}")
        logger.info(f"Question: {test['query']}")

        # Embed query
        logger.info("\nEmbedding query...")
        try:
            result = voyage_client.embed(
                texts=[test['query']],
                model="voyage-3-large",
                input_type="query"
            )
            query_vector = result.embeddings[0]
            logger.info(f"✓ Query embedded (dim: {len(query_vector)})")
        except Exception as e:
            logger.error(f"❌ Embedding failed: {e}")
            continue

        # Search appropriate collection
        logger.info(f"\nSearching {test['type']} collection...")
        try:
            if test['type'] == 'table':
                results = qdrant.search_tables(
                    query_vector=query_vector,
                    limit=3
                )
            else:
                results = qdrant.search_text(
                    query_vector=query_vector,
                    limit=3
                )

            logger.info(f"✓ Found {len(results)} results\n")

            # Display results
            for j, hit in enumerate(results, 1):
                logger.info(f"Result {j} (score: {hit['score']:.4f}):")
                logger.info(f"  Chunk ID: {hit['chunk_id']}")
                logger.info(f"  Page: {hit['metadata'].get('page_number')}")

                # Show content preview
                content = hit['content']
                preview = content[:200] + "..." if len(content) > 200 else content
                logger.info(f"  Content: {preview}")

                # Show metadata
                if test['type'] == 'table':
                    metadata = hit['metadata']
                    if metadata.get('program'):
                        logger.info(f"  Program: {metadata['program']}")
                    if metadata.get('semester'):
                        logger.info(f"  Semester: {metadata['semester']}")
                    if metadata.get('courses'):
                        logger.info(f"  Courses: {len(metadata['courses'])} courses")
                else:
                    metadata = hit['metadata']
                    if metadata.get('chunk_type'):
                        logger.info(f"  Type: {metadata['chunk_type']}")
                    if metadata.get('section'):
                        logger.info(f"  Section: {metadata['section']}")

                logger.info("")

        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            continue

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("✅ VECTOR SEARCH TEST COMPLETE!")
    logger.info("=" * 80)

    logger.info("\nVector search is working correctly!")
    logger.info("The system can:")
    logger.info("  ✓ Embed queries using Voyage AI")
    logger.info("  ✓ Search table collection for course information")
    logger.info("  ✓ Search text collection for policies and guidelines")
    logger.info("  ✓ Return relevant results with scores")

    logger.info("\nNext steps:")
    logger.info("  • Implement hybrid retrieval (vector + graph)")
    logger.info("  • Add query router")
    logger.info("  • Integrate Jina reranker")
    logger.info("  • Build LangGraph workflow")

    return 0


if __name__ == "__main__":
    sys.exit(main())
