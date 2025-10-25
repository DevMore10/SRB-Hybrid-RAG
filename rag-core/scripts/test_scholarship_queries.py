"""
Test Scholarship queries on the knowledge graph.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def main():
    """Test scholarship queries."""
    logger.info("=" * 80)
    logger.info("TESTING SCHOLARSHIP QUERIES")
    logger.info("=" * 80)

    settings = get_settings()

    # Connect to Neo4j
    logger.info("\nConnecting to Neo4j...")
    neo4j_manager = Neo4jManager(
        uri=settings.neo4j_uri,
        username=settings.neo4j_username,
        password=settings.neo4j_password,
        database=settings.neo4j_database,
    )

    try:
        neo4j_manager.verify_connectivity()
        logger.info("Connected successfully\n")
    except Exception as e:
        logger.error(f"Connection failed: {e}")
        return 1

    # Test 1: Find all scholarships
    logger.info("Test 1: Find all scholarships")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    RETURN s.name AS name, s.provider AS provider, s.type AS type
    ORDER BY s.name
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} scholarships:")
    for r in results:
        logger.info(f"  - {r['name']}")
        logger.info(f"    Provider: {r['provider']}")
        logger.info(f"    Type: {r['type']}")

    # Test 2: Find merit-based scholarships
    logger.info("\n\nTest 2: Find merit-based scholarships")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    WHERE s.type = 'Merit-based'
    RETURN s.name AS name, s.provider AS provider
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} merit-based scholarships:")
    for r in results:
        logger.info(f"  - {r['name']} ({r['provider']})")

    # Test 3: Find scholarships by provider
    logger.info("\n\nTest 3: Find scholarships by Ministry of Minority Affairs")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    WHERE s.provider CONTAINS 'Minority'
    RETURN s.name AS name, s.type AS type, s.eligibility AS eligibility
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} scholarships:")
    for r in results:
        logger.info(f"  - {r['name']}")
        logger.info(f"    Type: {r['type']}")
        logger.info(f"    Eligibility: {r['eligibility']}")

    # Test 4: Count scholarships by type
    logger.info("\n\nTest 4: Count scholarships by type")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    RETURN s.type AS type, count(*) AS count
    ORDER BY count DESC
    """
    results = neo4j_manager.execute_query(query)
    logger.info("Scholarship types:")
    for r in results:
        logger.info(f"  {r['type']}: {r['count']}")

    # Test 5: Count scholarships by provider
    logger.info("\n\nTest 5: Count scholarships by provider")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    RETURN s.provider AS provider, count(*) AS count
    ORDER BY count DESC
    """
    results = neo4j_manager.execute_query(query)
    logger.info("Scholarship providers:")
    for r in results:
        logger.info(f"  {r['provider']}: {r['count']}")

    # Test 6: Get full details of UGC scholarship
    logger.info("\n\nTest 6: Get details of UGC Scholarships")
    logger.info("-" * 80)
    query = """
    MATCH (s:Scholarship)
    WHERE s.name CONTAINS 'UGC'
    RETURN s.name AS name, s.provider AS provider, s.description AS description, s.eligibility AS eligibility
    """
    results = neo4j_manager.execute_query(query)
    if results:
        for r in results:
            logger.info(f"Name: {r['name']}")
            logger.info(f"Provider: {r['provider']}")
            logger.info(f"Description: {r['description']}")
            logger.info(f"Eligibility: {r['eligibility']}")

    neo4j_manager.close()

    logger.info("\n" + "=" * 80)
    logger.info("SCHOLARSHIP QUERY TESTS COMPLETE")
    logger.info("=" * 80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
