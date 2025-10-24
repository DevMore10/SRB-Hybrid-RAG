"""
Quick script to inspect table pages and understand structure.
This helps us build the table parser regex patterns.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings
from ingestion.pdf_parser import PDFParser


def inspect_table_pages():
    """Find and display pages with tables."""
    settings = get_settings()

    print("=" * 80)
    print("SRB PDF - Table Page Inspector")
    print("=" * 80)
    print()

    with PDFParser() as parser:
        # Extract all pages to find table pages
        print(f"Scanning {settings.pdf_path.name}...")
        pages = parser.extract_pages(settings.pdf_path)

        # Find pages with tables
        table_pages = [p for p in pages if p.has_tables]

        print(f"Found {len(table_pages)} pages with potential tables\n")
        print("=" * 80)

        # Display first 3 table pages in detail
        for i, page in enumerate(table_pages[:3]):
            print(f"\nTABLE PAGE {i+1}: Page {page.page_number}")
            print("-" * 80)
            print(page.text)
            print("-" * 80)
            print(f"Character count: {page.char_count}")
            print("=" * 80)

            if i < 2:
                print("\n")


if __name__ == "__main__":
    inspect_table_pages()
