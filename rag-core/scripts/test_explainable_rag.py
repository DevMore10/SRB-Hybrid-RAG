"""
Test Explainable RAG Pipeline.

Demonstrates full transparency: where chunks came from (Vector DB vs Knowledge Graph),
confidence scores, and decision paths.
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever, JinaReranker
from generation import (
    GeminiClient,
    ContextBuilder,
    SYSTEM_PROMPT,
    format_user_prompt,
    ExplainabilityTracker
)


def test_explainable_query(query: str):
    """
    Test explainable RAG pipeline.

    Shows:
    - Which database (Vector/Graph) each chunk came from
    - Why that retrieval strategy was chosen
    - Confidence scores
    - Full decision path
    """
    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")
    neo4j_uri = os.getenv("NEO4J_URI")
    neo4j_user = os.getenv("NEO4J_USERNAME")
    neo4j_pass = os.getenv("NEO4J_PASSWORD")
    jina_key = os.getenv("JINA_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    print("="*80)
    print("EXPLAINABLE RAG SYSTEM")
    print("="*80)

    # Initialize components
    print("\nInitializing components...")
    vector = VectorRetriever(qdrant_url, qdrant_key, voyage_key)
    graph = GraphRetriever(neo4j_uri, neo4j_user, neo4j_pass)
    hybrid = HybridRetriever(vector, graph)
    reranker = JinaReranker(jina_key)
    context_builder = ContextBuilder()
    llm = GeminiClient(gemini_key)

    # Initialize explainability tracker
    tracker = ExplainabilityTracker()

    print(f"\n{'='*80}")
    print(f"QUERY: {query}")
    print(f"{'='*80}")

    # Step 1: Hybrid Retrieval
    print("\n[Step 1/4] Hybrid Retrieval...")
    results, intent = hybrid.retrieve_with_context(query, top_k=15)
    tracker.track_query(query, intent)

    # Step 2: Reranking
    print("[Step 2/4] Reranking...")
    reranked = reranker.rerank(query, results, top_k=8)
    tracker.track_retrieval(results, reranked)

    # Step 3: Context Building
    print("[Step 3/4] Building Context...")
    context = context_builder.build_context(reranked)

    # Step 4: Generation
    print("[Step 4/4] Generating Answer...")
    prompt = format_user_prompt(query, context)
    answer = llm.generate(prompt, SYSTEM_PROMPT)

    # Generate explainable result
    explainable_result = tracker.generate_explanation(answer)

    # Print full explanation
    tracker.print_explanation(explainable_result)

    # Cleanup
    graph.close()

    return explainable_result


def main():
    """Run explainable RAG tests"""

    test_queries = [
        "What is the attendance requirement for students?",
        "Who is the Vice Chancellor?",
        "What courses are in the first semester of B.Tech Computer Science?"
    ]

    print("\n" + "="*80)
    print("TESTING EXPLAINABLE RAG SYSTEM")
    print("="*80)
    print("\nThis will demonstrate full transparency:")
    print("- Vector Database (Qdrant) vs Knowledge Graph (Neo4j) sources")
    print("- Retrieval strategy decisions")
    print("- Confidence scores")
    print("- Complete decision paths")

    for i, query in enumerate(test_queries, 1):
        print(f"\n\n{'#'*80}")
        print(f"TEST {i}/{len(test_queries)}")
        print(f"{'#'*80}")

        test_explainable_query(query)

        if i < len(test_queries):
            input("\n\nPress Enter to continue to next query...")

    print("\n\n" + "="*80)
    print("ALL TESTS COMPLETED!")
    print("="*80)
    print("\nYour RAG system is now FULLY EXPLAINABLE!")
    print("Every answer shows:")
    print("  ✓ Source database (Vector DB / Knowledge Graph)")
    print("  ✓ Retrieval strategy reasoning")
    print("  ✓ Confidence scores")
    print("  ✓ Complete decision path")

    return 0


if __name__ == "__main__":
    sys.exit(main())
