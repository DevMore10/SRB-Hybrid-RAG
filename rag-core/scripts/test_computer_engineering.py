"""
Debug why computer engineering semester query fails.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever

load_dotenv()

# Initialize
v = VectorRetriever(
    qdrant_url=os.getenv("QDRANT_URL"),
    qdrant_api_key=os.getenv("QDRANT_API_KEY"),
    voyage_api_key=os.getenv("VOYAGE_API_KEY")
)

g = GraphRetriever(
    neo4j_uri=os.getenv("NEO4J_URI"),
    neo4j_username=os.getenv("NEO4J_USERNAME"),
    neo4j_password=os.getenv("NEO4J_PASSWORD")
)

h = HybridRetriever(v, g)

query = "courses provided in computer engineering semester 1"

print("="*80)
print(f"DEBUGGING QUERY: {query}")
print("="*80)

# Test 1: Check if graph has computer engineering courses
print("\n1. Checking graph for 'computer engineering':")
print("-"*80)
results = g.search_by_entity_name("computer engineering", entity_types=["Course"])
print(f"Found {len(results)} results")
for r in results[:5]:
    print(f"  - {r.content[:80]}")

# Test 2: Check if graph has 'engineering' courses
print("\n2. Checking graph for 'engineering':")
print("-"*80)
results = g.search_by_entity_name("engineering", entity_types=["Course"])
print(f"Found {len(results)} results")
for r in results[:5]:
    print(f"  - {r.content[:80]}")

# Test 3: Hybrid retrieval
print("\n3. Hybrid retrieval:")
print("-"*80)
results, intent = h.retrieve_with_context(query, top_k=20)

vector_count = sum(1 for r in results if r.source in ['vector', 'vector_text', 'vector_table'])
graph_count = sum(1 for r in results if r.source == 'graph')

print(f"Intent: {intent.query_type} | use_graph: {intent.use_graph}")
print(f"Results: {len(results)} total ({vector_count} vector, {graph_count} graph)")

if graph_count > 0:
    print("\nGraph results:")
    for r in [r for r in results if r.source == 'graph'][:5]:
        print(f"  - {r.content[:80]}")

# Test 4: Check what keywords are extracted
print("\n4. Keywords extracted from query:")
print("-"*80)
stop_words = {"tell", "me", "about", "what", "is", "the", "a", "an", "are",
             "how", "does", "do", "can", "you", "explain", "describe", "show",
             "give", "provide", "find", "get", "help", "with", "for", "in", "on"}

words = query.lower().split()
keywords = [w.strip('?.,!') for w in words if w not in stop_words and len(w) > 2]
print(f"Keywords: {keywords}")

for keyword in keywords[:3]:
    print(f"\nSearching graph for '{keyword}':")
    results = g.search_course(keyword, include_prerequisites=False, include_offerings=False)
    print(f"  Found {len(results)} courses")

g.close()
print("\n" + "="*80)
