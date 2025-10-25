"""Explore SRB.json structure"""
import json
import pprint

with open('d:/SRB/data/processed/SRB.json', encoding='utf-8') as f:
    data = json.load(f)

# Check page 9 (policy page)
page = data['pages'][9]
print("Page keys:", list(page.keys()))
print("\nPage number:", page.get('page'))
print("\nHas 'items'?", 'items' in page)
print("Has 'text'?", 'text' in page)
print("Has 'markdown'?", 'markdown' in page)

if 'items' in page:
    print(f"\nNumber of items: {len(page['items'])}")
    print("\nFirst 3 items:")
    for i, item in enumerate(page['items'][:3]):
        print(f"\nItem {i}:")
        print(f"  Type: {item.get('type')}")
        print(f"  Keys: {list(item.keys())}")
        if 'text' in item:
            print(f"  Text preview: {item['text'][:100]}")

if 'text' in page:
    print(f"\nPage-level text length: {len(page['text'])}")
    print(f"Preview: {page['text'][:200]}")

if 'markdown' in page:
    print(f"\nPage-level markdown length: {len(page['markdown'])}")
    print(f"Preview: {page['markdown'][:200]}")
