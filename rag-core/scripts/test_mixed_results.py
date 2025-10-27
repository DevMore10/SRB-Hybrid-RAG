"""
Direct test of hybrid retrieval to see both DB results.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever


def main():
    """Test hybrid retrieval directly (before reranking)"""
    print("="*80)
    print("DIRECT HYBRID RETRIEVAL TEST (Before Reranking)")
    print("="*80)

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

    # Test query
    query = "What courses have high credits?"

    print(f"\nQuery: '{query}'")
    print("-"*80)

    # Get results BEFORE reranking
    results, intent = hybrid.retrieve_with_context(query, top_k=20)

    vector_results = [r for r in results if r.source in ["vector", "vector_text", "vector_table"]]
    graph_results = [r for r in results if r.source == "graph"]

    print(f"\nIntent: {intent.query_type}")
    print(f"use_vector: {intent.use_vector} | use_graph: {intent.use_graph}")
    print(f"\nTotal Results: {len(results)}")
    print(f"  - Vector: {len(vector_results)}")
    print(f"  - Graph: {len(graph_results)}\n")

    if graph_results:
        print("GRAPH RESULTS:")
        for i, r in enumerate(graph_results[:5], 1):
            print(f"  {i}. {r.content[:60]}... (score: {r.score:.3f})")

    if vector_results:
        print(f"\nVECTOR RESULTS:")
        for i, r in enumerate(vector_results[:5], 1):
            content_preview = r.content[:60].replace('\n', ' ')
            print(f"  {i}. {content_preview}... (score: {r.score:.3f})")

    # Close
    graph_retriever.close()

    print("\n" + "="*80)
    if graph_results and vector_results:
        print("SUCCESS: Hybrid retrieval returned results from BOTH databases!")
        print(f"After reranking, the top sources will be selected from this pool.")
    print("="*80)


if __name__ == "__main__":
    main()
