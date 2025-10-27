"""
Test script to check if Neo4j knowledge graph has data.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import GraphRetriever

def main():
    """Test if graph has data"""
    print("Testing Neo4j Knowledge Graph Data")
    print("="*80)

    # Load environment
    load_dotenv()

    # Initialize graph retriever
    graph = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    print("\n1. Testing: Get all node labels")
    print("-"*80)

    query = "MATCH (n) RETURN DISTINCT labels(n) as labels, count(*) as count"
    with graph.driver.session() as session:
        result = session.run(query)
        records = list(result)

        if not records:
            print("ERROR: No nodes found in the database!")
        else:
            print(f"Found {len(records)} different node types:")
            for record in records:
                print(f"  - {record['labels']}: {record['count']} nodes")

    print("\n2. Testing: Search for course 'COMP 6721'")
    print("-"*80)

    results = graph.search_course("COMP 6721", include_prerequisites=True, include_offerings=True)
    print(f"Found {len(results)} results")
    for result in results[:3]:
        print(f"  - Source: {result.source}")
        print(f"    Content: {result.content[:100]}...")
        print()

    print("\n3. Testing: Search by entity name 'computer science'")
    print("-"*80)

    results = graph.search_by_entity_name("computer science")
    print(f"Found {len(results)} results")
    for result in results[:3]:
        print(f"  - Source: {result.source}")
        print(f"    Content: {result.content[:100]}...")
        print()

    print("\n4. Testing: Raw Cypher query for any Course nodes")
    print("-"*80)

    query = "MATCH (c:Course) RETURN c.code as code, c.name as name LIMIT 10"
    with graph.driver.session() as session:
        result = session.run(query)
        records = list(result)

        if not records:
            print("ERROR: No Course nodes found!")
        else:
            print(f"Found {len(records)} courses:")
            for record in records:
                print(f"  - {record.get('code', 'N/A')}: {record.get('name', 'N/A')}")

    # Close
    graph.close()
    print("\n" + "="*80)
    print("Test completed!")


if __name__ == "__main__":
    main()
