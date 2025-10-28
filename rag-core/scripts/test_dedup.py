"""
Test deduplication of course results
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from retrieval.vector_retriever import VectorRetriever
from retrieval.graph_retriever import GraphRetriever
from retrieval.hybrid_retriever import HybridRetriever

# Initialize
vector = VectorRetriever(
    qdrant_url=os.getenv("QDRANT_URL"),
    qdrant_api_key=os.getenv("QDRANT_API_KEY"),
    voyage_api_key=os.getenv("VOYAGE_API_KEY")
)

graph = GraphRetriever(
    neo4j_uri=os.getenv("NEO4J_URI"),
    neo4j_username=os.getenv("NEO4J_USERNAME"),
    neo4j_password=os.getenv("NEO4J_PASSWORD")
)

hybrid = HybridRetriever(vector, graph)

# Test query
print("=" * 80)
print("Query: tell me about calculus course")
print("=" * 80)

results = hybrid.retrieve("tell me about calculus course", top_k=10)

print(f"\nTotal results: {len(results)}")
print(f"Vector results: {sum(1 for r in results if r.source != 'graph')}")
print(f"Graph results: {sum(1 for r in results if r.source == 'graph')}")

print("\n" + "=" * 80)
print("RESULTS:")
print("=" * 80)

for i, result in enumerate(results, 1):
    print(f"\n{i}. [{result.source.upper()}] Score: {result.score:.3f}")
    print(f"   {result.content[:150]}...")
    if result.source == "graph" and "course_name" in result.metadata:
        print(f"   Course: {result.metadata['course_name']}")

graph.close()
