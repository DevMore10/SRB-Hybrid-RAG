"""
Debug hybrid retrieval to see why graph isn't being used.
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Import retrievers
from retrieval.vector_retriever import VectorRetriever
from retrieval.graph_retriever import GraphRetriever
from retrieval.hybrid_retriever import HybridRetriever

def main():
    """Test hybrid retrieval"""
    
    # Initialize retrievers
    logger.info("Initializing retrievers...")
    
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
    
    hybrid_retriever = HybridRetriever(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever
    )
    
    # Test queries
    test_queries = [
        "how many credits in first semester",
        "tell me about calculus course",
        "what are elective courses",
        "courses in semester 1",
        "Business Analytics program courses"
    ]
    
    for query in test_queries:
        logger.info(f"\n{'='*80}")
        logger.info(f"Query: {query}")
        logger.info(f"{'='*80}")
        
        # Get results
        results = hybrid_retriever.retrieve(query, top_k=5)
        
        logger.info(f"\nTotal results: {len(results)}")
        
        # Count by source
        vector_count = sum(1 for r in results if r.source == "vector")
        graph_count = sum(1 for r in results if r.source == "graph")
        
        logger.info(f"Vector results: {vector_count}")
        logger.info(f"Graph results: {graph_count}")
        
        # Show top 3 results
        logger.info("\nTop 3 results:")
        for i, result in enumerate(results[:3], 1):
            logger.info(f"\n{i}. [{result.source.upper()}] Score: {result.score:.3f}")
            logger.info(f"   Content: {result.content[:150]}...")
            if result.metadata:
                logger.info(f"   Metadata: {result.metadata}")
    
    # Close connections
    vector_retriever.close()
    graph_retriever.close()

if __name__ == "__main__":
    main()
