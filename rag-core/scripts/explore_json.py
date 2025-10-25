"""
Quick script to explore the SRB.json structure
"""
import json
from pathlib import Path

json_path = Path(__file__).parent.parent.parent / "data" / "processed" / "SRB.json"

with open(json_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

pages = data['pages']
print(f"Total pages: {len(pages)}")

# Find pages with tables
pages_with_tables = []
for page in pages:
    items = page.get('items', [])
    tables = [item for item in items if item.get('type') == 'table']
    if tables:
        pages_with_tables.append({
            'page_num': page['page'],
            'table_count': len(tables)
        })

print(f"Pages with tables: {len(pages_with_tables)}")
print(f"First few pages with tables: {pages_with_tables[:5]}")

# Examine a table structure
page_with_table = pages[75]  # Page 76 (0-indexed)
items = page_with_table.get('items', [])
tables = [item for item in items if item.get('type') == 'table']

if tables:
    table = tables[0]
    print("\n=== Table Structure ===")
    print(f"Keys in table: {list(table.keys())}")
    print(f"\nMarkdown preview:\n{table.get('md', '')[:500]}...")
else:
    print("No tables found on page 76")
