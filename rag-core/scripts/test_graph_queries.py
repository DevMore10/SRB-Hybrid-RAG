"""
Test queries for the expanded knowledge graph.

Demonstrates queries for:
- Finding people by designation
- Finding committee members
- Finding reporting relationships
- Course and program queries
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def test_person_queries(neo4j: Neo4jManager):
    """Test person-related queries."""
    logger.info("\n" + "=" * 80)
    logger.info("PERSON QUERIES")
    logger.info("=" * 80)

    # Query 1: Find all Vice Chancellors
    logger.info("\n1. Find Vice Chancellor:")
    query = """
    MATCH (p:Person)
    WHERE p.designation CONTAINS 'Vice Chancellor' AND NOT p.designation CONTAINS 'Pro'
    RETURN p.name AS name, p.designation AS designation, p.role_type AS role
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['name']} ({row['designation']})")

    # Query 2: Find all Pro Vice-Chancellors
    logger.info("\n2. Find Pro Vice-Chancellors:")
    query = """
    MATCH (p:Person)
    WHERE p.designation CONTAINS 'Pro Vice-Chancellor'
    RETURN p.name AS name, p.designation AS designation
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['name']} ({row['designation']})")

    # Query 3: Find all Faculty
    logger.info("\n3. Find Faculty members:")
    query = """
    MATCH (p:Person)
    WHERE p.role_type = 'Faculty'
    RETURN p.name AS name, p.designation AS designation
    LIMIT 10
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['name']} ({row['designation']})")
    if len(results) > 10:
        logger.info(f"   ... and {len(results) - 10} more")

    # Query 4: Count people by role type
    logger.info("\n4. People count by role type:")
    query = """
    MATCH (p:Person)
    RETURN p.role_type AS role, count(*) AS count
    ORDER BY count DESC
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['role']}: {row['count']}")


def test_committee_queries(neo4j: Neo4jManager):
    """Test committee-related queries."""
    logger.info("\n" + "=" * 80)
    logger.info("COMMITTEE QUERIES")
    logger.info("=" * 80)

    # Query 1: Find all committees
    logger.info("\n1. All committees:")
    query = """
    MATCH (c:Committee)
    RETURN c.name AS name, c.page_number AS page
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['name']} (Page {row['page']})")

    # Query 2: Find committee chair
    logger.info("\n2. Committee chairpersons:")
    query = """
    MATCH (p:Person)-[:CHAIRS]->(c:Committee)
    RETURN p.name AS chair, c.name AS committee
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['chair']} chairs {row['committee']}")

    # Query 3: Find committee members
    logger.info("\n3. Committee members:")
    query = """
    MATCH (p:Person)-[:MEMBER_OF]->(c:Committee)
    RETURN c.name AS committee, collect(p.name) AS members
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"\n   {row['committee']}:")
        for member in row['members']:
            logger.info(f"      - {member}")


def test_reporting_queries(neo4j: Neo4jManager):
    """Test reporting relationship queries."""
    logger.info("\n" + "=" * 80)
    logger.info("REPORTING RELATIONSHIPS")
    logger.info("=" * 80)

    # Query 1: Who reports to Vice Chancellor?
    logger.info("\n1. Who reports to Vice Chancellor:")
    query = """
    MATCH (p1:Person)-[:REPORTS_TO]->(p2:Person)
    WHERE p2.designation CONTAINS 'Vice Chancellor' AND NOT p2.designation CONTAINS 'Pro'
    RETURN p1.name AS subordinate, p1.designation AS title
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['subordinate']} ({row['title']})")

    # Query 2: Full reporting chain
    logger.info("\n2. Organizational hierarchy:")
    query = """
    MATCH path = (p1:Person)-[:REPORTS_TO*]->(p2:Person)
    WHERE NOT (p2)-[:REPORTS_TO]->()
    RETURN p1.name AS person, p1.designation AS role,
           length(path) AS levels, p2.name AS reports_to_ultimately
    ORDER BY levels DESC, person
    LIMIT 10
    """
    results = neo4j.execute_query(query)
    for row in results:
        logger.info(f"   - {row['person']} ({row['role']}) -> {row['levels']} levels -> {row['reports_to_ultimately']}")


def test_integrated_queries(neo4j: Neo4jManager):
    """Test queries that combine people with courses/programs."""
    logger.info("\n" + "=" * 80)
    logger.info("INTEGRATED QUERIES (Future Enhancement)")
    logger.info("=" * 80)

    logger.info("\nNote: Currently people are not linked to courses/programs.")
    logger.info("Future enhancements will add:")
    logger.info("  - TEACHES relationships (Person -> Course)")
    logger.info("  - HEADS relationships (Person -> Department)")
    logger.info("  - ADVISES relationships (Person -> Student)")


def test_graph_stats(neo4j: Neo4jManager):
    """Display overall graph statistics."""
    logger.info("\n" + "=" * 80)
    logger.info("GRAPH STATISTICS")
    logger.info("=" * 80)

    stats = neo4j.get_graph_stats()

    logger.info(f"\nTotal nodes: {stats.get('total_nodes', 0)}")
    logger.info(f"Total relationships: {stats.get('total_relationships', 0)}")

    logger.info("\nNode breakdown:")
    for label, count in stats.get('nodes', {}).items():
        logger.info(f"  - {label}: {count}")

    logger.info("\nRelationship breakdown:")
    for rel_type, count in stats.get('relationships', {}).items():
        logger.info(f"  - {rel_type}: {count}")


def main():
    """Run all test queries."""
    logger.info("=" * 80)
    logger.info("TESTING EXPANDED KNOWLEDGE GRAPH")
    logger.info("=" * 80)

    # Load settings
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
        logger.info("Connected successfully")

        # Run test queries
        test_graph_stats(neo4j_manager)
        test_person_queries(neo4j_manager)
        test_committee_queries(neo4j_manager)
        test_reporting_queries(neo4j_manager)
        test_integrated_queries(neo4j_manager)

        logger.info("\n" + "=" * 80)
        logger.info("ALL TESTS COMPLETE")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Error: {e}")
        return 1
    finally:
        neo4j_manager.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
