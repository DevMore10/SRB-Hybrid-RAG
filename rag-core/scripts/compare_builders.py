"""
Compare different graph builder approaches.

Run this to see side-by-side comparison of:
- Standard builder
- Enhanced builder  
- LangChain builder
- LlamaIndex builder (when implemented)
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager


def get_graph_stats(neo4j_manager: Neo4jManager) -> dict:
    """Get detailed graph statistics."""
    stats = neo4j_manager.get_graph_stats()
    
    # Add more detailed stats
    try:
        # Count relationship types
        with neo4j_manager._driver.session(database=neo4j_manager.database) as session:
            result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as rel_type, count(r) as count
                ORDER BY count DESC
            """)
            
            rel_breakdown = {record["rel_type"]: record["count"] for record in result}
            stats["relationship_breakdown"] = rel_breakdown
            
            # Sample some courses
            result = session.run("""
                MATCH (c:Course)
                RETURN c.code as code, c.name as name
                LIMIT 5
            """)
            
            stats["sample_courses"] = [
                f"{record['code']}: {record['name']}" 
                for record in result
            ]
        
    except Exception as e:
        logger.warning(f"Could not get detailed stats: {e}")
    
    return stats


def print_stats(builder_name: str, stats: dict):
    """Pretty print builder statistics."""
    logger.info(f"\n{'='*60}")
    logger.info(f"📊 {builder_name} Results")
    logger.info(f"{'='*60}")
    logger.info(f"Total Nodes: {stats.get('total_nodes', 0)}")
    logger.info(f"Total Relationships: {stats.get('total_relationships', 0)}")
    logger.info("")
    
    if stats.get('nodes'):
        logger.info("Node Breakdown:")
        for label, count in stats['nodes'].items():
            logger.info(f"  • {label}: {count}")
        logger.info("")
    
    if stats.get('relationship_breakdown'):
        logger.info("Relationship Types:")
        for rel_type, count in stats['relationship_breakdown'].items():
            logger.info(f"  • {rel_type}: {count}")
        logger.info("")
    
    if stats.get('sample_courses'):
        logger.info("Sample Courses:")
        for course in stats['sample_courses']:
            logger.info(f"  • {course}")


def main():
    """Run comparison."""
    logger.info("🔬 Knowledge Graph Builder Comparison")
    logger.info("")
    logger.info("This will help you choose the best builder for your needs.")
    logger.info("")
    
    settings = get_settings()
    json_path = settings.llamaindex_json_path
    
    if not json_path.exists():
        logger.error(f"SRB.json not found at: {json_path}")
        return 1
    
    # Connect to Neo4j
    neo4j_manager = Neo4jManager(
        uri=settings.neo4j_uri,
        username=settings.neo4j_username,
        password=settings.neo4j_password,
        database=settings.neo4j_database,
    )
    
    try:
        neo4j_manager.verify_connectivity()
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
        return 1
    
    # Get current stats
    current_stats = get_graph_stats(neo4j_manager)
    
    if current_stats.get('total_nodes', 0) == 0:
        logger.warning("⚠ Graph is empty!")
        logger.info("")
        logger.info("Build a graph first:")
        logger.info("  python scripts/build_graph.py --mode langchain")
        neo4j_manager.close()
        return 1
    
    print_stats("Current Graph", current_stats)
    
    logger.info("")
    logger.info("💡 To test different builders:")
    logger.info("")
    logger.info("  # Standard (original)")
    logger.info("  python scripts/build_graph.py --clear")
    logger.info("")
    logger.info("  # Enhanced (all semesters)")
    logger.info("  python scripts/build_graph.py --clear --enhanced")
    logger.info("")
    logger.info("  # LangChain (LLM-powered)")
    logger.info("  python scripts/build_graph.py --clear --mode langchain")
    logger.info("")
    logger.info("  # LlamaIndex (coming soon)")
    logger.info("  python scripts/build_graph.py --clear --mode llamaindex")
    logger.info("")
    
    neo4j_manager.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
