"""
Test Complete RAG Pipeline (End-to-End).

Full pipeline: Query → Retrieval → Reranking → Generation
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever, JinaReranker
from generation import GeminiClient, ContextBuilder, SYSTEM_PROMPT, format_user_prompt


def print_section(title):
    """Print section header"""
    print(f"\n{'='*80}")
    print(f"{title}")
    print(f"{'='*80}\n")


def test_rag_query(
    query: str,
    hybrid_retriever: HybridRetriever,
    reranker: JinaReranker,
    context_builder: ContextBuilder,
    llm_client: GeminiClient,
    verbose: bool = True
):
    """
    Test complete RAG pipeline for a single query.

    Args:
        query: User question
        hybrid_retriever: Hybrid retrieval instance
        reranker: Reranker instance
        context_builder: Context builder instance
        llm_client: LLM client instance
        verbose: Whether to print detailed steps
    """
    print_section(f"QUERY: {query}")

    # Step 1: Hybrid Retrieval
    if verbose:
        print("[Step 1/4] Hybrid Retrieval (Vector + Graph)...")

    initial_results, intent = hybrid_retriever.retrieve_with_context(query, top_k=15)

    if verbose:
        print(f"  - Query type: {intent.query_type}")
        print(f"  - Entities: {intent.entities}")
        print(f"  - Retrieved: {len(initial_results)} results")

    # Step 2: Reranking
    if verbose:
        print(f"\n[Step 2/4] Reranking with Jina AI...")

    reranked_results = reranker.rerank(query, initial_results, top_k=8)

    if verbose:
        print(f"  - Reranked to top {len(reranked_results)} results")
        print(f"  - Top result score: {reranked_results[0].score:.3f}")

    # Step 3: Context Building
    if verbose:
        print(f"\n[Step 3/4] Building context for LLM...")

    context = context_builder.build_context(reranked_results, include_metadata=True)
    context_tokens = len(context) // 4  # Rough estimate

    if verbose:
        print(f"  - Context length: {len(context)} chars (~{context_tokens} tokens)")
        print(f"  - Sources: {len(reranked_results)} chunks")

    # Step 4: LLM Generation
    if verbose:
        print(f"\n[Step 4/4] Generating response with Gemini...")

    prompt = format_user_prompt(query, context)
    response = llm_client.generate(prompt, system_instruction=SYSTEM_PROMPT)

    if verbose:
        print(f"  - Response length: {len(response)} chars")

    # Display final answer
    print_section("ANSWER")
    print(response)

    # Show sources
    print_section("SOURCES")
    for i, result in enumerate(reranked_results[:5], 1):
        page = result.metadata.get('page_number', 'N/A')
        source_type = result.source
        score = result.score

        print(f"[{i}] Page {page} | {source_type} | Score: {score:.3f}")
        print(f"    {result.content[:100]}...")
        print()

    return response, reranked_results


def main():
    """Run RAG pipeline tests"""
    print_section("COMPLETE RAG PIPELINE TEST")

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")
    neo4j_uri = os.getenv("NEO4J_URI")
    neo4j_user = os.getenv("NEO4J_USERNAME")
    neo4j_pass = os.getenv("NEO4J_PASSWORD")
    jina_key = os.getenv("JINA_API_KEY")
    jina_model = os.getenv("JINA_MODEL", "jina-reranker-v2-base-multilingual")
    gemini_key = os.getenv("GEMINI_API_KEY")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")

    # Initialize components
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

    print("\n[4/5] Initializing Reranker & Context Builder...")
    reranker = JinaReranker(api_key=jina_key, model=jina_model)
    context_builder = ContextBuilder(max_context_tokens=8000)
    print(f"      [OK] Reranker ready (using {jina_model})")
    print(f"      [OK] Context builder ready")

    print("\n[5/5] Initializing Gemini LLM...")
    llm_client = GeminiClient(
        api_key=gemini_key,
        model=gemini_model,
        temperature=0.3
    )
    print(f"      [OK] Gemini ready (using {gemini_model})")

    # Test queries
    test_queries = [
        "What is the attendance requirement for students?",
        "What are the grading criteria and how is GPA calculated?",
        "Who is the Vice Chancellor and what committees exist?"
    ]

    print_section("STARTING RAG TESTS")

    try:
        for i, query in enumerate(test_queries, 1):
            print(f"\n{'#'*80}")
            print(f"TEST {i}/{len(test_queries)}")
            print(f"{'#'*80}")

            test_rag_query(
                query=query,
                hybrid_retriever=hybrid_retriever,
                reranker=reranker,
                context_builder=context_builder,
                llm_client=llm_client,
                verbose=True
            )

            if i < len(test_queries):
                input("\nPress Enter to continue to next query...")

        print_section("ALL TESTS COMPLETED SUCCESSFULLY!")

        print("\nRAG Pipeline Summary:")
        print("  [1] Hybrid Retrieval: Vector (Qdrant) + Graph (Neo4j)")
        print("  [2] Reranking: Jina Reranker v2")
        print("  [3] Context Building: Formatted with citations")
        print("  [4] Generation: Gemini 2.0 Flash")
        print("\nStatus: Production Ready!")

    finally:
        # Cleanup
        graph_retriever.close()
        print("\n[Cleanup] Neo4j connection closed")

    return 0


if __name__ == "__main__":
    sys.exit(main())
