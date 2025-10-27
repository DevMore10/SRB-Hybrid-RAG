"""
Debug graph retrieval in hybrid retriever
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever

def main():
    """Debug graph retrieval"""
    print("Debugging Graph Retrieval in Hybrid Retriever")
    print("="*80)

    # Load environment
    load_dotenv()

    # Initialize retrievers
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

    # Test query
    query = "Tell me about the Calculus course"

    print(f"\nQuery: {query}")
    print("-"*80)

    # Test direct graph search first
    print("\n1. Direct graph.search_course('Calculus'):")
    graph_results = graph_retriever.search_course("Calculus")
    print(f"   Found {len(graph_results)} results")
    for result in graph_results[:3]:
        print(f"   - {result.content[:80]}...")

    # Test direct graph search with full query
    print("\n2. Direct graph.search_course('{query}'):")
    graph_results = graph_retriever.search_course(query)
    print(f"   Found {len(graph_results)} results")
    for result in graph_results[:3]:
        print(f"   - {result.content[:80]}...")

    # Test entity search
    print("\n3. Direct graph.search_by_entity_name('{query}', entity_types=['Course']):")
    entity_results = graph_retriever.search_by_entity_name(query, entity_types=["Course"])
    print(f"   Found {len(entity_results)} results")
    for result in entity_results[:3]:
        print(f"   - {result.content[:80]}...")

    # Test hybrid retrieval
    print("\n4. Hybrid retrieval:")
    results, intent = hybrid.retrieve_with_context(query, top_k=15)
    print(f"   Intent: {intent.query_type}")
    print(f"   use_vector: {intent.use_vector}, use_graph: {intent.use_graph}")
    print(f"   Total results: {len(results)}")

    vector_count = sum(1 for r in results if r.source in ["vector", "vector_text", "vector_table"])
    graph_count = sum(1 for r in results if r.source == "graph")

    print(f"   Vector: {vector_count}, Graph: {graph_count}")

    print("\n   Top 5 results:")
    for i, result in enumerate(results[:5], 1):
        print(f"   {i}. [{result.source.upper()}] Score: {result.score:.3f}")
        print(f"      Content: {result.content[:80]}...")

    # Close
    graph_retriever.close()
    print("\n" + "="*80)
    print("Debug completed!")


if __name__ == "__main__":
    main()
