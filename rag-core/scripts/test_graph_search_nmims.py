"""
Test graph retriever with NMIMS course names.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import GraphRetriever

def main():
    """Test NMIMS course searches"""
    print("Testing Graph Retriever with NMIMS Data")
    print("="*80)

    # Load environment
    load_dotenv()

    # Initialize graph retriever
    graph = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    print("\n1. Search for 'Calculus' course")
    print("-"*80)
    results = graph.search_course("Calculus")
    print(f"Found {len(results)} results:")
    for result in results:
        print(f"  - {result.content}")
        print(f"    Metadata: {result.metadata}")
        print()

    print("\n2. Search for 'Programming' course")
    print("-"*80)
    results = graph.search_course("Programming")
    print(f"Found {len(results)} results:")
    for result in results[:3]:
        print(f"  - {result.content}")
        print()

    print("\n3. Search by entity name 'B.Tech'")
    print("-"*80)
    results = graph.search_by_entity_name("B.Tech")
    print(f"Found {len(results)} results:")
    for result in results[:5]:
        print(f"  - {result.content[:100]}...")
        print()

    # Close
    graph.close()
    print("="*80)
    print("Test completed!")


if __name__ == "__main__":
    main()
