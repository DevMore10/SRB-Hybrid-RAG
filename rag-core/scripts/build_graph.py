"""
Build the knowledge graph from SRB data.

Parses SRB.json and populates Neo4j with courses, programs, and relationships.
"""

import sys
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager
from graph.builder import GraphBuilder
from graph.builder_enhanced import EnhancedGraphBuilder


def main():
    """Build the knowledge graph."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Build the knowledge graph from SRB data")
    parser.add_argument("--clear", action="store_true", help="Clear existing graph before building")
    parser.add_argument("--no-prompt", action="store_true", help="Don't prompt if graph exists")
    parser.add_argument("--enhanced", action="store_true", help="Use enhanced parser (captures ALL semesters)")
    parser.add_argument("--mode", type=str, choices=["standard", "enhanced", "langchain", "llamaindex", "hybrid"], 
                        default=None, help="Graph builder mode (overrides --enhanced flag)")
    args = parser.parse_args()

    logger.info("=== Building Knowledge Graph ===")
    logger.info("")

    # Load settings
    try:
        settings = get_settings()
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")
        logger.error("Make sure .env file exists with all required credentials")
        return 1

    # Verify SRB.json exists
    json_path = settings.llamaindex_json_path
    if not json_path.exists():
        logger.error(f"SRB.json not found at: {json_path}")
        logger.error("Make sure data/processed/SRB.json exists")
        return 1

    logger.info(f"Using SRB data from: {json_path}")

    # Connect to Neo4j
    logger.info("Connecting to Neo4j...")
    try:
        neo4j_manager = Neo4jManager(
            uri=settings.neo4j_uri,
            username=settings.neo4j_username,
            password=settings.neo4j_password,
            database=settings.neo4j_database,
        )
        neo4j_manager.verify_connectivity()
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
        logger.error("Run: python scripts/setup_neo4j.py first")
        return 1

    # Check if graph already has data
    stats = neo4j_manager.get_graph_stats()
    if stats.get('total_nodes', 0) > 0:
        logger.warning(f"Graph already contains {stats['total_nodes']} nodes")

        if args.clear:
            logger.info("--clear flag set: Clearing existing graph...")
            neo4j_manager.clear_graph(confirm=True)
            logger.info("✓ Graph cleared")
        elif args.no_prompt:
            logger.info("--no-prompt flag set: Keeping existing graph")
            neo4j_manager.close()
            return 0
        else:
            try:
                response = input("Clear existing graph and rebuild? (yes/no): ").strip().lower()
                if response == 'yes':
                    logger.info("Clearing existing graph...")
                    neo4j_manager.clear_graph(confirm=True)
                    logger.info("✓ Graph cleared")
                else:
                    logger.info("Keeping existing graph. Exiting.")
                    neo4j_manager.close()
                    return 0
            except (EOFError, KeyboardInterrupt):
                logger.info("\nKeeping existing graph. Exiting.")
                neo4j_manager.close()
                return 0

    # Build the graph
    logger.info("")
    
    # Determine which builder to use
    builder_mode = args.mode or ("enhanced" if args.enhanced else "standard")
    
    if builder_mode == "langchain":
        logger.info("🤖 Building graph using LangChain + Gemini 2.5 Pro...")
        logger.info("   This uses LLM to extract implicit relationships")
    elif builder_mode == "llamaindex":
        logger.info("🦙 Building graph using LlamaIndex KnowledgeGraphIndex...")
        logger.info("   This uses semantic understanding for entity extraction")
    elif builder_mode == "hybrid":
        logger.info("🔀 Building graph using Hybrid approach...")
        logger.info("   Combines Enhanced parsing + LangChain semantics")
    elif builder_mode == "enhanced":
        logger.info("📊 Building graph from SRB data (ENHANCED MODE - All Semesters)...")
    else:
        logger.info("📊 Building graph from SRB data (Standard Mode)...")
    logger.info("")

    try:
        # Choose builder based on mode
        if builder_mode == "langchain":
            from graph.builder_langchain import LangChainGraphBuilder
            builder = LangChainGraphBuilder(neo4j_manager)
            logger.info("Using LangChainGraphBuilder (Gemini 2.5 Pro + structured parsing)")
            
        elif builder_mode == "llamaindex":
            from graph.builder_llamaindex import LlamaIndexGraphBuilder
            builder = LlamaIndexGraphBuilder(neo4j_manager)
            logger.info("Using LlamaIndexGraphBuilder (semantic entity extraction)")
            
        elif builder_mode == "hybrid":
            from graph.builder_hybrid import HybridGraphBuilder
            builder = HybridGraphBuilder(neo4j_manager)
            logger.info("Using HybridGraphBuilder (Enhanced + LangChain semantics)")
            
        elif builder_mode == "enhanced":
            builder = EnhancedGraphBuilder(neo4j_manager)
            logger.info("Using EnhancedGraphBuilder (captures continuation tables)")
            
        else:  # standard
            builder = GraphBuilder(neo4j_manager)
            logger.info("Using Standard GraphBuilder (first semesters only)")

        result = builder.build_graph(json_path)

        logger.info("")
        logger.info("✅ Knowledge Graph built successfully!")
        logger.info("")
        logger.info("📈 Summary:")
        logger.info(f"  • Courses created: {result['courses']}")
        logger.info(f"  • Programs created: {result['programs']}")
        logger.info(f"  • Semesters created: {result['semesters']}")
        logger.info(f"  • Departments created: {result['departments']}")
        logger.info(f"  • Tables processed: {result['tables_processed']}")
        logger.info("")

        # Get final stats
        final_stats = neo4j_manager.get_graph_stats()
        logger.info("📊 Final Graph Statistics:")
        logger.info(f"  Total nodes: {final_stats.get('total_nodes', 0)}")
        logger.info(f"  Total relationships: {final_stats.get('total_relationships', 0)}")
        logger.info("")

        if final_stats.get('nodes'):
            logger.info("  Node breakdown:")
            for label, count in final_stats['nodes'].items():
                logger.info(f"    - {label}: {count}")

        if final_stats.get('relationships'):
            logger.info("")
            logger.info("  Relationship breakdown:")
            for rel_type, count in final_stats['relationships'].items():
                logger.info(f"    - {rel_type}: {count}")

        # Export graph to Cypher file
        logger.info("")
        logger.info("Exporting graph to Cypher file...")
        export_path = settings.graph_export_path
        neo4j_manager.export_to_cypher(str(export_path))
        logger.info(f"✓ Exported to: {export_path}")

    except Exception as e:
        logger.error(f"Failed to build graph: {e}")
        import traceback
        traceback.print_exc()
        neo4j_manager.close()
        return 1

    # Close connection
    neo4j_manager.close()

    logger.info("")
    logger.info("✅ Complete! Knowledge graph is ready.")
    logger.info("")
    logger.info("Next steps:")
    logger.info("  • Visualize graph at: https://console.neo4j.io/")
    logger.info("  • Test queries with Neo4j Browser")
    logger.info("  • Continue with hybrid retrieval implementation")
    logger.info("")

    return 0


if __name__ == "__main__":
    sys.exit(main())
