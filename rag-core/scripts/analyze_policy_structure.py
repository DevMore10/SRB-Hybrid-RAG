"""
Analyze policy structure in SRB.json pages 6-20.
"""
import json

with open('d:/SRB/data/processed/SRB.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Sample pages to understand policy structure
for page_num in [9, 10, 11, 12, 13]:
    print('\n' + '='*80)
    print(f'PAGE {page_num}')
    print('='*80)
    page_data = [p for p in data.get('pages', []) if p.get('page') == page_num]
    if page_data:
        items = page_data[0].get('items', [])
        for i, item in enumerate(items[:10]):
            item_type = item.get('type', '')
            if item_type == 'heading':
                text = item.get('text', '').strip()
                if text:
                    print(f'\n[HEADING {i}]: {text}')
            elif item_type == 'text':
                text = item.get('text', '').strip()
                if text and len(text) > 20:
                    print(f'[TEXT {i}]: {text[:250]}')
