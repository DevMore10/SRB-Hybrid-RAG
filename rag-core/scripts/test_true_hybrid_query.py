"""
Test queries that truly need BOTH databases.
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
logger.add(sys.stdout, level="WARNING")  # Only show warnings and errors


def test_query(rag, query_text):
    """Test a single query"""
    print(f"\n{'='*80}")
    print(f"QUERY: {query_text}")
    print(f"{'='*80}\n")

    result = rag.query(query_text, verbose=False)

    # Count sources
    sources = result.get('sources', [])
    vector_sources = [s for s in sources if s['source_type'] in ['vector', 'vector_text', 'vector_table']]
    graph_sources = [s for s in sources if s['source_type'] == 'graph']

    print(f"ANSWER (first 200 chars):")
    print("-"*80)
    print(result['answer'][:200] + "...\n")

    print(f"SOURCES: {len(sources)} total ({len(vector_sources)} vector, {len(graph_sources)} graph)")
    print(f"Strategy: {result.get('retrieval_strategy')}")
    print(f"Confidence: {result.get('confidence', {}).get('overall', 0):.1%}\n")

    if graph_sources:
        print("Graph sources:")
        for s in graph_sources[:2]:
            print(f"  - Page {s.get('page', 'N/A')}, Score: {s['score']:.3f}")

    if vector_sources:
        print("Vector sources:")
        for s in vector_sources[:2]:
            print(f"  - Page {s.get('page', 'N/A')}, Score: {s['score']:.3f}")

    return len(vector_sources) > 0 and len(graph_sources) > 0


def main():
    """Test various hybrid queries"""
    print("="*80)
    print("TESTING TRUE HYBRID QUERIES (Need BOTH databases)")
    print("="*80)

    load_dotenv()

    # Initialize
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

    # Queries designed to use BOTH databases
    queries = [
        # Course + policy context
        "What are the credits for Calculus and what is the grading policy?",

        # Course structure + attendance
        "Tell me about Programming courses and the attendance requirements",

        # Semester structure + general info
        "What Engineering courses are in Semester I?",

        # Just a course name (for comparison)
        "Calculus",
    ]

    results = []
    for query in queries:
        used_both = test_query(rag, query)
        results.append((query, used_both))

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    for query, used_both in results:
        status = "BOTH DBs" if used_both else "Single DB"
        print(f"[{status}] {query[:50]}...")

    # Close
    if hasattr(graph_retriever, 'close'):
        graph_retriever.close()


if __name__ == "__main__":
    main()
