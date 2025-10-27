"""
Final test of simplified hybrid retrieval approach.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever

def test_query(hybrid, query):
    """Test a single query"""
    print(f"\nQuery: '{query}'")
    print("-" * 80)

    results, intent = hybrid.retrieve_with_context(query, top_k=10)

    vector_count = sum(1 for r in results if r.source in ["vector", "vector_text", "vector_table"])
    graph_count = sum(1 for r in results if r.source == "graph")

    print(f"Intent: {intent.query_type} | use_vector: {intent.use_vector} | use_graph: {intent.use_graph}")
    print(f"Results: {len(results)} total ({vector_count} vector, {graph_count} graph)")

    if graph_count > 0:
        print("Graph results found:")
        for r in [r for r in results if r.source == "graph"][:3]:
            print(f"  - {r.content[:70]}...")

def main():
    """Test various query types"""
    print("=" * 80)
    print("TESTING SIMPLIFIED HYBRID RETRIEVAL")
    print("=" * 80)

    load_dotenv()

    vector_retriever = VectorRetriever(
        qdrant_url=os.getenv("QDRANT_URL"),
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        voyage_api_key=os.getenv("VOYAGE_API_KEY")
    )

    graph_retriever = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    hybrid = HybridRetriever(vector_retriever, graph_retriever)

    # Test different query patterns
    queries = [
        # Course queries - should find graph data
        "Tell me about Calculus",
        "What is Programming",
        "Physics course",
        "Critical Thinking",

        # Policy queries - should use vector only
        "What is the attendance policy?",
        "How do I apply for scholarships?",

        # Mixed/ambiguous queries - should try both
        "Semester I courses",
        "B.Tech program",
        "Engineering courses",
    ]

    for query in queries:
        test_query(hybrid, query)

    graph_retriever.close()
    print("\n" + "=" * 80)
    print("TESTING COMPLETED")
    print("=" * 80)

if __name__ == "__main__":
    main()
