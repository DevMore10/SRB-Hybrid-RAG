"""
Test Policy queries on the knowledge graph.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def main():
    """Test policy queries."""
    logger.info("=" * 80)
    logger.info("TESTING POLICY QUERIES")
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

    # Test 1: Find attendance policies
    logger.info("Test 1: Find attendance policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.category = 'Attendance'
    RETURN p.name AS name, p.section AS section, p.description AS description
    ORDER BY p.section
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} attendance policies:")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']}")
        logger.info(f"      {r['description'][:100]}...")

    # Test 2: Find examination policies
    logger.info("\n\nTest 2: Find examination policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.category = 'Examination'
    RETURN p.name AS name, p.section AS section
    ORDER BY p.section
    LIMIT 5
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found examination policies (showing first 5):")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']}")

    # Test 3: Search policies by keyword
    logger.info("\n\nTest 3: Search for scholarship policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.name CONTAINS 'Scholarship' OR p.category = 'Scholarship'
    RETURN p.name AS name, p.category AS category, p.section AS section
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} scholarship-related policies:")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']} (Category: {r['category']})")

    # Test 4: Find library policies
    logger.info("\n\nTest 4: Find library policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.category = 'Library'
    RETURN p.name AS name, p.section AS section
    ORDER BY p.section
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} library policies:")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']}")

    # Test 5: Count policies by category
    logger.info("\n\nTest 5: Count policies by category")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    RETURN p.category AS category, count(*) AS count
    ORDER BY count DESC
    """
    results = neo4j_manager.execute_query(query)
    logger.info("Policy distribution:")
    for r in results:
        logger.info(f"  {r['category']}: {r['count']}")

    # Test 6: Find academic guidelines
    logger.info("\n\nTest 6: Find academic policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.category = 'Academic'
    RETURN p.name AS name, p.section AS section
    ORDER BY p.section
    LIMIT 10
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found academic policies (showing first 10):")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']}")

    # Test 7: Find admission policies
    logger.info("\n\nTest 7: Find admission policies")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE p.category = 'Admission'
    RETURN p.name AS name, p.section AS section, p.applies_to AS applies_to
    ORDER BY p.section
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} admission policies:")
    for r in results:
        logger.info(f"  [{r['section']}] {r['name']}")
        logger.info(f"      Applies to: {r['applies_to']}")

    # Test 8: Full text search in policy content
    logger.info("\n\nTest 8: Search for 'attendance' in policy content")
    logger.info("-" * 80)
    query = """
    MATCH (p:Policy)
    WHERE toLower(p.content) CONTAINS 'attendance'
    RETURN p.name AS name, p.category AS category
    LIMIT 5
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found policies mentioning 'attendance' (showing first 5):")
    for r in results:
        logger.info(f"  {r['name']} (Category: {r['category']})")

    neo4j_manager.close()

    logger.info("\n" + "=" * 80)
    logger.info("POLICY QUERY TESTS COMPLETE")
    logger.info("=" * 80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
