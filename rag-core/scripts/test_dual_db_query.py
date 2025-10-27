"""
Test a query that uses BOTH Vector DB and Knowledge Graph.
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
logger.add(sys.stdout, level="INFO")


def main():
    """Test a query that should use both databases"""
    print("="*80)
    print("TESTING DUAL DATABASE QUERY")
    print("="*80)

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

    # Test query - designed to use both databases
    query = "Tell me about the Physics course and its credits"

    print(f"\n{'='*80}")
    print(f"QUERY: {query}")
    print(f"{'='*80}\n")

    # Run query
    result = rag.query(query, verbose=False)

    # Display results
    print("ANSWER:")
    print("-"*80)
    print(result['answer'])
    print()

    print("\nRETRIEVAL STRATEGY:")
    print("-"*80)
    print(f"Strategy: {result.get('retrieval_strategy')}")
    print(f"Why: {result.get('why_strategy')}")
    print()

    print("\nSOURCES:")
    print("-"*80)
    sources = result.get('sources', [])

    vector_sources = [s for s in sources if s['source_type'] in ['vector', 'vector_text', 'vector_table']]
    graph_sources = [s for s in sources if s['source_type'] == 'graph']

    print(f"Total: {len(sources)} sources ({len(vector_sources)} vector, {len(graph_sources)} graph)\n")

    if graph_sources:
        print("GRAPH SOURCES (Neo4j Knowledge Graph):")
        for i, source in enumerate(graph_sources, 1):
            print(f"  {i}. [Page {source.get('page', 'N/A')}] Score: {source['score']:.3f}")
            print(f"     Database: {source['database']}")
        print()

    if vector_sources:
        print("VECTOR SOURCES (Qdrant Vector Database):")
        for i, source in enumerate(vector_sources[:3], 1):  # Show top 3
            print(f"  {i}. [Page {source.get('page', 'N/A')}] Score: {source['score']:.3f}")
            print(f"     Database: {source['database']}")
        print()

    print("\nCONFIDENCE SCORES:")
    print("-"*80)
    confidence = result.get('confidence', {})
    print(f"Overall: {confidence.get('overall', 0):.1%}")
    print(f"Retrieval Quality: {confidence.get('retrieval_quality', 0):.1%}")
    print(f"Answer Grounding: {confidence.get('answer_grounding', 0):.1%}")
    print(f"Citation Coverage: {confidence.get('citation_coverage', 0):.1%}")

    # Close connections
    if hasattr(graph_retriever, 'close'):
        graph_retriever.close()

    print("\n" + "="*80)
    if graph_sources and vector_sources:
        print("SUCCESS: Query used BOTH databases!")
        print(f"  - {len(graph_sources)} results from Neo4j Knowledge Graph")
        print(f"  - {len(vector_sources)} results from Qdrant Vector Database")
    elif graph_sources:
        print("Query used ONLY Knowledge Graph")
    elif vector_sources:
        print("Query used ONLY Vector Database")
    else:
        print("WARNING: No sources found")
    print("="*80)


if __name__ == "__main__":
    main()
