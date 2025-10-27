"""
Test RAG pipeline with NMIMS-appropriate queries.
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
    answer = result['answer']
    print(f"Answer: {answer[:300]}...")
    if len(answer) > 300:
        print(f"    ... (total {len(answer)} chars)\n")
    else:
        print()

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
        page = source.get('page')

        icon = "[GRAPH]" if source_type == "graph" else "[VECTOR]"
        page_info = f"Page {page}" if page else "N/A"
        print(f"  {icon} {database} | {page_info} | Score: {score:.3f}")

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
    """Run tests with NMIMS-appropriate queries"""
    print("Testing RAG Pipeline with NMIMS Data")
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

    # Test cases with NMIMS-appropriate queries
    test_cases = [
        # Course queries (should use Graph + Vector)
        ("Tell me about the Calculus course", "NMIMS Course Query - Calculus"),

        ("What is the Programming for Problem Solving course?", "NMIMS Course Query - Programming"),

        ("Tell me about Critical Thinking", "NMIMS Course Query - Critical Thinking"),

        # General policy queries (should use Vector only)
        ("What is the attendance policy?", "General Policy Query"),

        ("How do I apply for scholarships?", "Scholarship Policy Query"),

        # Program/structure queries
        ("What courses are offered in Semester I?", "Semester Query"),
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
