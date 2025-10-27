"""
Test Complete Retrieval Pipeline with Reranking.

Demonstrates the full RAG retrieval flow:
1. Hybrid retrieval (vector + graph)
2. Reranking with Jina
3. Final result presentation
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import (
    VectorRetriever,
    GraphRetriever,
    HybridRetriever,
    JinaReranker,
    SimpleReranker
)


def print_results(results, title="Results"):
    """Pretty print retrieval results"""
    print(f"\n{'='*80}")
    print(f"{title}")
    print(f"{'='*80}")

    if not results:
        print("No results found.")
        return

    for i, result in enumerate(results, 1):
        print(f"\n[{i}] Score: {result.score:.3f} | Source: {result.source}")

        # Show entity type if available
        entity_type = result.metadata.get('entity_type', 'N/A')
        print(f"    Type: {entity_type}")

        # Show rerank info if available
        if 'rerank_score' in result.metadata:
            orig = result.metadata.get('original_score', 0)
            print(f"    Rerank: {orig:.3f} -> {result.score:.3f}")

        # Content preview
        content_preview = result.content[:150].replace('\n', ' ')
        print(f"    Content: {content_preview}...")

        if i >= 5:  # Only show top 5
            remaining = len(results) - 5
            if remaining > 0:
                print(f"\n... and {remaining} more results")
            break


def test_complete_pipeline(hybrid, reranker, use_jina=True):
    """
    Test complete retrieval pipeline.

    Args:
        hybrid: HybridRetriever instance
        reranker: JinaReranker or SimpleReranker instance
        use_jina: Whether to use Jina reranker
    """
    test_queries = [
        {
            "query": "What is the attendance requirement for students?",
            "description": "General policy question (vector-focused)"
        },
        {
            "query": "What are the grading criteria and GPA calculation?",
            "description": "Academic regulation question"
        },
        {
            "query": "What courses are offered in the first semester?",
            "description": "Course structure question (table-focused)"
        }
    ]

    for i, test in enumerate(test_queries, 1):
        query = test["query"]
        description = test["description"]

        print(f"\n\n{'#'*80}")
        print(f"TEST {i}: {description}")
        print(f"QUERY: {query}")
        print(f"{'#'*80}")

        # Step 1: Hybrid retrieval
        print(f"\n[Step 1] Hybrid Retrieval (Vector + Graph)...")
        initial_results, intent = hybrid.retrieve_with_context(query, top_k=15)

        print(f"         Intent: {intent.query_type}")
        print(f"         Entities: {intent.entities}")
        print(f"         Retrieved: {len(initial_results)} results")

        print_results(initial_results[:5], "Initial Results (Top 5)")

        # Step 2: Reranking
        print(f"\n[Step 2] Reranking with {'Jina AI' if use_jina else 'Simple Reranker'}...")
        reranked_results = reranker.rerank(query, initial_results, top_k=8)

        print(f"         Reranked: {len(reranked_results)} results")

        print_results(reranked_results, "Final Reranked Results")


def compare_rerankers(hybrid, jina_reranker, simple_reranker):
    """Compare Jina vs Simple reranker"""
    query = "What is the minimum GPA required to pass?"

    print(f"\n\n{'#'*80}")
    print(f"RERANKER COMPARISON")
    print(f"QUERY: {query}")
    print(f"{'#'*80}")

    # Get initial results
    initial_results, _ = hybrid.retrieve_with_context(query, top_k=15)
    print(f"\nRetrieved {len(initial_results)} initial results")

    # Jina reranking
    print(f"\n[1] Jina Reranker:")
    jina_results = jina_reranker.rerank(query, initial_results, top_k=5)
    print_results(jina_results, "Jina Reranked (Top 5)")

    # Simple reranking
    print(f"\n[2] Simple Reranker:")
    simple_results = simple_reranker.rerank(query, initial_results, top_k=5)
    print_results(simple_results, "Simple Reranked (Top 5)")


def main():
    """Run complete retrieval pipeline tests"""
    print("="*80)
    print("COMPLETE RETRIEVAL PIPELINE TEST")
    print("="*80)

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")
    neo4j_uri = os.getenv("NEO4J_URI")
    neo4j_user = os.getenv("NEO4J_USERNAME")
    neo4j_pass = os.getenv("NEO4J_PASSWORD")
    jina_key = os.getenv("JINA_API_KEY")

    # Initialize retrievers
    print("\n[1/5] Initializing Vector Retriever...")
    vector_retriever = VectorRetriever(
        qdrant_url=qdrant_url,
        qdrant_api_key=qdrant_key,
        voyage_api_key=voyage_key
    )
    print("      [OK] Vector retriever ready")

    print("\n[2/5] Initializing Graph Retriever...")
    graph_retriever = GraphRetriever(
        neo4j_uri=neo4j_uri,
        neo4j_username=neo4j_user,
        neo4j_password=neo4j_pass
    )
    print("      [OK] Graph retriever ready")

    print("\n[3/5] Initializing Hybrid Retriever...")
    hybrid_retriever = HybridRetriever(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever
    )
    print("      [OK] Hybrid retriever ready")

    print("\n[4/5] Initializing Jina Reranker...")
    jina_model = os.getenv("JINA_MODEL", "jina-reranker-v2-base-multilingual")
    jina_reranker = JinaReranker(api_key=jina_key, model=jina_model)
    print(f"      [OK] Jina reranker ready (using {jina_model})")

    print("\n[5/5] Initializing Simple Reranker (fallback)...")
    simple_reranker = SimpleReranker()
    print("      [OK] Simple reranker ready")

    # Run tests
    print("\n\n" + "="*80)
    print("STARTING TESTS")
    print("="*80)

    try:
        # Test complete pipeline with Jina
        test_complete_pipeline(hybrid_retriever, jina_reranker, use_jina=True)

        # Compare rerankers
        # compare_rerankers(hybrid_retriever, jina_reranker, simple_reranker)

        print("\n\n" + "="*80)
        print("[OK] ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*80)

        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print("\nRetrieval Pipeline Components:")
        print("  [1] VectorRetriever - Semantic search in Qdrant")
        print("  [2] GraphRetriever - Structured search in Neo4j")
        print("  [3] HybridRetriever - Combines vector + graph results")
        print("  [4] JinaReranker - Final precision ranking")
        print("\nPipeline Flow:")
        print("  Query -> Intent Parser -> Hybrid Retrieval -> Reranking -> Top Results")
        print("\nReady for integration with LLM generation!")

    finally:
        # Cleanup
        graph_retriever.close()
        print("\n[Cleanup] Neo4j connection closed")

    return 0


if __name__ == "__main__":
    sys.exit(main())
