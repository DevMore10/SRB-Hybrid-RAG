"""
Setup script for Neo4j AuraDB.

Initializes Neo4j connection, creates indexes and constraints.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def main():
    """Setup Neo4j database."""
    logger.info("=== Neo4j Setup ===")

    # Load settings
    try:
        settings = get_settings()
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")
        logger.error("Make sure .env file exists with Neo4j credentials")
        return 1

    # Connect to Neo4j
    logger.info("Connecting to Neo4j AuraDB...")
    try:
        neo4j_manager = Neo4jManager(
            uri=settings.neo4j_uri,
            username=settings.neo4j_username,
            password=settings.neo4j_password,
            database=settings.neo4j_database,
        )
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
        logger.error("Check your Neo4j credentials in .env file")
        return 1

    # Verify connectivity
    try:
        neo4j_manager.verify_connectivity()
    except Exception as e:
        logger.error(f"Neo4j connectivity test failed: {e}")
        neo4j_manager.close()
        return 1

    # Create indexes and constraints
    logger.info("Creating indexes and constraints...")
    try:
        neo4j_manager.create_indexes_and_constraints()
    except Exception as e:
        logger.error(f"Failed to create indexes/constraints: {e}")
        neo4j_manager.close()
        return 1

    # Get current graph stats
    logger.info("Checking graph statistics...")
    try:
        stats = neo4j_manager.get_graph_stats()
        logger.info(f"Current graph state:")
        logger.info(f"  Total nodes: {stats.get('total_nodes', 0)}")
        logger.info(f"  Total relationships: {stats.get('total_relationships', 0)}")

        if stats.get('total_nodes', 0) > 0:
            logger.info("  Node breakdown:")
            for label, count in stats.get('nodes', {}).items():
                logger.info(f"    - {label}: {count}")

        if stats.get('total_relationships', 0) > 0:
            logger.info("  Relationship breakdown:")
            for rel_type, count in stats.get('relationships', {}).items():
                logger.info(f"    - {rel_type}: {count}")
    except Exception as e:
        logger.warning(f"Could not retrieve stats: {e}")

    # Close connection
    neo4j_manager.close()

    logger.info("")
    logger.info("✅ Neo4j setup complete!")
    logger.info("")
    logger.info("Next steps:")
    logger.info("  1. Run: python scripts/build_graph.py")
    logger.info("  2. This will populate the knowledge graph from SRB data")
    logger.info("")

    return 0


if __name__ == "__main__":
    sys.exit(main())
