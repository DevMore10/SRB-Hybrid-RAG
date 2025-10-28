"""
Test full content of graph results
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from retrieval.graph_retriever import GraphRetriever

graph = GraphRetriever(
    neo4j_uri=os.getenv("NEO4J_URI"),
    neo4j_username=os.getenv("NEO4J_USERNAME"),
    neo4j_password=os.getenv("NEO4J_PASSWORD")
)

print("=" * 80)
print("Testing: search_course('calculus')")
print("=" * 80)

results = graph.search_course('calculus')

print(f"\nFound {len(results)} results\n")

for i, result in enumerate(results, 1):
    print(f"\n{i}. {result.metadata.get('course_name', 'N/A')}")
    print(f"   Credits: {result.metadata.get('course_code', 'N/A')}")
    print(f"   Programs: {result.metadata.get('programs', [])}")
    print(f"   Departments: {result.metadata.get('departments', [])}")
    print(f"\n   Full content:")
    print(f"   {result.content}")
    print("-" * 80)

graph.close()
