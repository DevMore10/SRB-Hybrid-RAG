"""
Test Location and Contact queries on the knowledge graph.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def main():
    """Test location queries."""
    logger.info("=" * 80)
    logger.info("TESTING LOCATION QUERIES")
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

    # Test 1: Find all police stations
    logger.info("Test 1: Find all police stations")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)
    WHERE l.type CONTAINS 'Police'
    RETURN l.name AS name, l.area AS area, l.type AS type
    ORDER BY l.name
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} police stations:")
    for r in results:
        logger.info(f"  - {r['name']} ({r['area']}) - Type: {r['type']}")

    # Test 2: Find Juhu Police Station contact
    logger.info("\n\nTest 2: Find Juhu Police Station contact")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)-[:HAS_CONTACT]->(c:Contact)
    WHERE l.name CONTAINS 'Juhu'
    RETURN l.name AS location, c.phone AS phone, c.contact_type AS type
    """
    results = neo4j_manager.execute_query(query)
    if results:
        for r in results:
            logger.info(f"Location: {r['location']}")
            logger.info(f"Phone: {r['phone']}")
            logger.info(f"Type: {r['type']}")
    else:
        logger.info("No results found")

    # Test 3: Find all emergency numbers
    logger.info("\n\nTest 3: Find all emergency numbers (100, 101, 102, 108, 112)")
    logger.info("-" * 80)
    query = """
    MATCH (c:Contact)
    WHERE c.phone IN ['100', '101', '102', '108', '112']
    RETURN c.phone AS number, c.description AS description
    ORDER BY c.phone
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} emergency numbers:")
    for r in results:
        logger.info(f"  {r['number']}: {r['description']}")

    # Test 4: Find all hospitals
    logger.info("\n\nTest 4: Find all hospitals")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)
    WHERE l.type CONTAINS 'Hospital' OR l.name CONTAINS 'Hospital'
    RETURN l.name AS name, l.area AS area
    ORDER BY l.name
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} hospitals:")
    for r in results:
        logger.info(f"  - {r['name']} ({r['area']})")

    # Test 5: Find fire brigade contacts
    logger.info("\n\nTest 5: Find fire brigade contacts")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)-[:HAS_CONTACT]->(c:Contact)
    WHERE l.type CONTAINS 'Fire'
    RETURN l.name AS location, c.phone AS phone
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} fire brigade contacts:")
    for r in results:
        logger.info(f"  {r['location']}: {r['phone']}")

    # Test 6: Find ambulance services
    logger.info("\n\nTest 6: Find ambulance services")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)-[:HAS_CONTACT]->(c:Contact)
    WHERE l.type CONTAINS 'Ambulance'
    RETURN l.name AS service, c.phone AS phone
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} ambulance services:")
    for r in results:
        logger.info(f"  {r['service']}: {r['phone']}")

    # Test 7: Count locations by type
    logger.info("\n\nTest 7: Count locations by type")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)
    RETURN l.type AS type, count(*) AS count
    ORDER BY count DESC
    """
    results = neo4j_manager.execute_query(query)
    logger.info("Location types:")
    for r in results:
        logger.info(f"  {r['type']}: {r['count']}")

    # Test 8: Find all locations with their contact counts
    logger.info("\n\nTest 8: Find locations with multiple contacts")
    logger.info("-" * 80)
    query = """
    MATCH (l:Location)-[:HAS_CONTACT]->(c:Contact)
    WITH l, count(c) AS contact_count
    WHERE contact_count > 1
    RETURN l.name AS location, l.type AS type, contact_count
    ORDER BY contact_count DESC
    """
    results = neo4j_manager.execute_query(query)
    logger.info(f"Found {len(results)} locations with multiple contacts:")
    for r in results:
        logger.info(f"  {r['location']} ({r['type']}): {r['contact_count']} contacts")

    neo4j_manager.close()

    logger.info("\n" + "=" * 80)
    logger.info("LOCATION QUERY TESTS COMPLETE")
    logger.info("=" * 80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
