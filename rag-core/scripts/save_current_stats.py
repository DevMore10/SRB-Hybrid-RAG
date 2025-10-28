"""Save current graph statistics before rebuilding."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.neo4j_client import Neo4jManager
from config import get_settings
from datetime import datetime

settings = get_settings()
nm = Neo4jManager(
    settings.neo4j_uri,
    settings.neo4j_username,
    settings.neo4j_password,
    settings.neo4j_database
)

try:
    nm.verify_connectivity()
    stats = nm.get_graph_stats()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    print("\n" + "="*60)
    print(f"GRAPH STATISTICS - {timestamp}")
    print("="*60)
    print(f"\nTotal Nodes: {stats['total_nodes']}")
    print(f"Total Relationships: {stats['total_relationships']}")
    
    if stats.get('nodes'):
        print("\nNode Breakdown:")
        for label, count in stats['nodes'].items():
            print(f"  • {label}: {count}")
    
    if stats.get('relationships'):
        print("\nRelationship Breakdown:")
        for rel_type, count in stats['relationships'].items():
            print(f"  • {rel_type}: {count}")
    
    print("\n" + "="*60)
    
finally:
    nm.close()
