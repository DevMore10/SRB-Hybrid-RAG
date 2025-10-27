"""
Test Hybrid Retrieval System (Vector + Graph).

Tests the combined retrieval system with sample queries.
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever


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
        print(f"    Type: {result.metadata.get('entity_type', 'N/A')}")
        print(f"    Content: {result.content[:200]}...")
        if len(result.content) > 200:
            print(f"             (... {len(result.content) - 200} more chars)")


def test_course_query(hybrid):
    """Test course-specific query"""
    query = "What are the prerequisites for COMP 6721?"

    print(f"\n\n{'#'*80}")
    print(f"QUERY: {query}")
    print(f"{'#'*80}")

    results, intent = hybrid.retrieve_with_context(query, top_k=8)

    print(f"\nDetected Intent: {intent.query_type}")
    print(f"Entities: {intent.entities}")
    print(f"Use Vector: {intent.use_vector}, Use Graph: {intent.use_graph}")

    print_results(results, "Top Results")


def test_program_query(hybrid):
    """Test program-specific query"""
    query = "What courses are in the Computer Science program?"

    print(f"\n\n{'#'*80}")
    print(f"QUERY: {query}")
    print(f"{'#'*80}")

    results, intent = hybrid.retrieve_with_context(query, top_k=8)

    print(f"\nDetected Intent: {intent.query_type}")
    print(f"Entities: {intent.entities}")
    print(f"Use Vector: {intent.use_vector}, Use Graph: {intent.use_graph}")

    print_results(results, "Top Results")


def test_general_query(hybrid):
    """Test general policy query"""
    query = "What is the GPA requirement for graduate students?"

    print(f"\n\n{'#'*80}")
    print(f"QUERY: {query}")
    print(f"{'#'*80}")

    results, intent = hybrid.retrieve_with_context(query, top_k=8)

    print(f"\nDetected Intent: {intent.query_type}")
    print(f"Entities: {intent.entities}")
    print(f"Use Vector: {intent.use_vector}, Use Graph: {intent.use_graph}")

    print_results(results, "Top Results")


def test_vector_only(vector_retriever):
    """Test vector search only"""
    query = "academic regulations and policies"

    print(f"\n\n{'#'*80}")
    print(f"VECTOR ONLY QUERY: {query}")
    print(f"{'#'*80}")

    results = vector_retriever.search_hybrid(query, top_k_tables=3, top_k_text=7)
    print_results(results, "Vector Search Results")


def test_graph_only(graph_retriever):
    """Test graph search only"""
    course_code = "COMP 6721"

    print(f"\n\n{'#'*80}")
    print(f"GRAPH ONLY QUERY: Course {course_code}")
    print(f"{'#'*80}")

    # Test course search
    print("\n[1] Course Info:")
    results = graph_retriever.search_course(course_code, include_prerequisites=True)
    print_results(results, "Course Search Results")

    # Test prerequisite chain
    print("\n[2] Prerequisite Chain:")
    chain = graph_retriever.search_prerequisite_chain(course_code, max_depth=3)
    print_results(chain, "Prerequisite Chain Results")


def main():
    """Run hybrid retrieval tests"""
    print("="*80)
    print("HYBRID RETRIEVAL SYSTEM TEST")
    print("="*80)

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")
    neo4j_uri = os.getenv("NEO4J_URI")
    neo4j_user = os.getenv("NEO4J_USERNAME")
    neo4j_pass = os.getenv("NEO4J_PASSWORD")

    # Initialize retrievers
    print("\n[1/3] Initializing Vector Retriever...")
    vector_retriever = VectorRetriever(
        qdrant_url=qdrant_url,
        qdrant_api_key=qdrant_key,
        voyage_api_key=voyage_key
    )
    print("      [OK] Vector retriever ready")

    print("\n[2/3] Initializing Graph Retriever...")
    graph_retriever = GraphRetriever(
        neo4j_uri=neo4j_uri,
        neo4j_username=neo4j_user,
        neo4j_password=neo4j_pass
    )
    print("      [OK] Graph retriever ready")

    print("\n[3/3] Initializing Hybrid Retriever...")
    hybrid_retriever = HybridRetriever(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever
    )
    print("      [OK] Hybrid retriever ready")

    # Run tests
    print("\n\n" + "="*80)
    print("STARTING TESTS")
    print("="*80)

    try:
        # Test 1: Vector only
        test_vector_only(vector_retriever)

        # Test 2: Graph only
        test_graph_only(graph_retriever)

        # Test 3: Hybrid - Course query
        test_course_query(hybrid_retriever)

        # Test 4: Hybrid - Program query
        test_program_query(hybrid_retriever)

        # Test 5: Hybrid - General query
        test_general_query(hybrid_retriever)

        print("\n\n" + "="*80)
        print("[OK] ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*80)

    finally:
        # Cleanup
        graph_retriever.close()
        print("\n[Cleanup] Neo4j connection closed")

    return 0


if __name__ == "__main__":
    sys.exit(main())
