import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever

load_dotenv()

v = VectorRetriever(os.getenv('QDRANT_URL'), os.getenv('QDRANT_API_KEY'), os.getenv('VOYAGE_API_KEY'))
g = GraphRetriever(os.getenv('NEO4J_URI'), os.getenv('NEO4J_USERNAME'), os.getenv('NEO4J_PASSWORD'))
h = HybridRetriever(v, g)

query = 'Calculus course'
results, intent = h.retrieve_with_context(query, top_k=20)

vector_count = sum(1 for r in results if r.source in ['vector', 'vector_text', 'vector_table'])
graph_count = sum(1 for r in results if r.source == 'graph')

print(f'Query: "{query}"')
print(f'Results: {len(results)} total ({vector_count} vector, {graph_count} graph)')
print(f'Intent: {intent.query_type} | use_graph: {intent.use_graph}')

if graph_count > 0:
    print(f'\nGRAPH SOURCES ({graph_count}):')
    for r in [r for r in results if r.source == 'graph'][:3]:
        print(f'  - {r.content[:70]}')

if vector_count > 0:
    print(f'\nVECTOR SOURCES ({vector_count}):')
    for r in [r for r in results if r.source != 'graph'][:3]:
        content = r.content[:70].replace('\n', ' ')
        print(f'  - {content}')

g.close()
print(f'\n{"="*60}')
status = 'BOTH DATABASES USED!' if (graph_count > 0 and vector_count > 0) else 'Single database'
print(status)
print('='*60)
