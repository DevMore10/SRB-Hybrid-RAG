"""
Test specific query about calculus in programs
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
query = "in what courses and programs is calculus as a subject ?"

print("=" * 80)
print(f"Query: {query}")
print("=" * 80)

results = hybrid.retrieve(query, top_k=10)

print(f"\nTotal results: {len(results)}")
print(f"Vector results: {sum(1 for r in results if r.source != 'graph')}")
print(f"Graph results: {sum(1 for r in results if r.source == 'graph')}")

print("\n" + "=" * 80)
print("GRAPH RESULTS (showing program information):")
print("=" * 80)

graph_results = [r for r in results if r.source == 'graph']
for i, result in enumerate(graph_results, 1):
    print(f"\n{i}. {result.metadata.get('course_name', 'N/A')}")
    programs = result.metadata.get('programs', [])
    if programs:
        print(f"   Programs ({len(programs)}):")
        for prog in programs:
            print(f"     - {prog}")
    else:
        print("   Programs: None found")
    print(f"   Content preview: {result.content[:150]}...")

print("\n" + "=" * 80)
print("ALL RESULTS (for LLM context):")
print("=" * 80)

for i, result in enumerate(results, 1):
    print(f"\n{i}. [{result.source.upper()}] Score: {result.score:.3f}")
    if result.source == 'graph' and 'programs' in result.metadata:
        print(f"   Programs: {', '.join(result.metadata['programs'][:3])}...")
    print(f"   {result.content[:200]}...")

graph.close()
