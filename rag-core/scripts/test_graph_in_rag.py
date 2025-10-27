"""
Test script to verify Knowledge Graph is being used in RAG pipeline.

Tests different query types to see which sources are used.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from loguru import logger
from retrieval import VectorRetriever, GraphRetriever, JinaReranker
from generation import GeminiClient
from orchestration import ConversationalRAG

# Configure logger
logger.remove()
logger.add(sys.stdout, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}")


def test_query(rag: ConversationalRAG, query: str, test_name: str):
    """Test a single query and show source breakdown"""
    print("\n" + "="*100)
    print(f"TEST: {test_name}")
    print("="*100)
    print(f"Query: {query}\n")

    result = rag.query(query, verbose=False)

    # Print answer
    print(f"Answer: {result['answer'][:200]}...\n")

    # Print strategy
    print(f"Retrieval Strategy: {result.get('retrieval_strategy')}")
    print(f"Why: {result.get('why_strategy')}\n")

    # Print source breakdown
    sources = result.get('sources', [])
    print(f"Sources ({len(sources)} total):")

    vector_count = 0
    graph_count = 0

    for source in sources:
        source_type = source['source_type']
        database = source['database']
        score = source['score']

        icon = "[GRAPH]" if source_type == "graph" else "[VECTOR]"
        print(f"  {icon} {database} | Score: {score:.3f}")

        if source_type == "graph":
            graph_count += 1
        else:
            vector_count += 1

    print(f"\nSummary: {vector_count} Vector + {graph_count} Graph sources")

    # Print confidence
    confidence = result.get('confidence', {})
    print(f"Confidence: {confidence.get('overall', 0):.1%}")

    return graph_count > 0  # Returns True if graph was used


def main():
    """Run tests"""
    print("Testing Knowledge Graph Integration in RAG Pipeline")
    print("="*100)

    # Load environment
    load_dotenv()

    # Initialize components
    print("\nInitializing RAG components...")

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

    reranker = JinaReranker(api_key=os.getenv("JINA_API_KEY"))
    llm_client = GeminiClient(api_key=os.getenv("GEMINI_API_KEY"))

    rag = ConversationalRAG(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever,
        reranker=reranker,
        llm_client=llm_client
    )

    print("RAG system initialized\n")

    # Test cases designed to trigger different retrieval strategies
    test_cases = [
        # Should use BOTH vector and graph (prerequisite query)
        ("What are the prerequisites for COMP 6721?", "Prerequisite Query (should use Graph + Vector)"),

        # Should use BOTH vector and graph (course query)
        ("Tell me about SOEN 6841 course", "Course Query (should use Graph + Vector)"),

        # Should use BOTH vector and graph (program query)
        ("What courses are in the Computer Science program?", "Program Query (should use Graph + Vector)"),

        # Should use ONLY vector (general policy query)
        ("What is the attendance policy?", "General Policy Query (should use Vector only)"),

        # Should use BOTH vector and graph (offering query)
        ("When is COMP 6721 offered?", "Offering Query (should use Graph + Vector)"),
    ]

    # Run tests
    results = []
    for query, test_name in test_cases:
        graph_used = test_query(rag, query, test_name)
        results.append((test_name, graph_used))

    # Print final summary
    print("\n" + "="*100)
    print("FINAL SUMMARY")
    print("="*100)

    for test_name, graph_used in results:
        status = "[GRAPH USED]" if graph_used else "[NO GRAPH]"
        print(f"{status} | {test_name}")

    total_graph_used = sum(1 for _, used in results if used)
    print(f"\nGraph was used in {total_graph_used}/{len(results)} test cases")

    # Close connections
    if hasattr(graph_retriever, 'close'):
        graph_retriever.close()

    print("\nTests completed!")


if __name__ == "__main__":
    main()
