"""
Test LlamaIndex Parser.

Validates that the parser correctly extracts:
- All pages from SRB.json
- Table blocks with rows and headers
- Text blocks with proper types
- Page-level metadata
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from ingestion.llamaindex_parser import LlamaIndexParser


def main():
    """Test LlamaIndex parser"""
    logger.info("=" * 80)
    logger.info("TESTING LLAMAINDEX PARSER")
    logger.info("=" * 80)

    # Initialize parser
    json_path = "d:/SRB/data/processed/SRB.json"
    parser = LlamaIndexParser(json_path)

    # Parse
    logger.info("\nParsing SRB.json...")
    pages = parser.parse()

    # Display stats
    stats = parser.get_stats()
    logger.info("\n" + "=" * 80)
    logger.info("PARSING STATISTICS")
    logger.info("=" * 80)
    logger.info(f"\nTotal pages: {stats['total_pages']}")
    logger.info(f"Pages with tables: {stats['pages_with_tables']}")
    logger.info(f"Total tables: {stats['total_tables']}")
    logger.info(f"Total text blocks: {stats['total_text_blocks']}")
    logger.info(f"\nAverage tables per page: {stats['avg_tables_per_page']:.2f}")
    logger.info(f"Average text blocks per page: {stats['avg_text_blocks_per_page']:.2f}")

    logger.info("\nText block types:")
    for block_type, count in stats['text_block_types'].items():
        logger.info(f"  {block_type}: {count}")

    # Sample specific pages
    logger.info("\n" + "=" * 80)
    logger.info("SAMPLE PAGES")
    logger.info("=" * 80)

    # Test page with tables (page 76 - B.Tech IT course structure)
    page_76 = parser.get_page(76)
    if page_76:
        logger.info(f"\nPage 76 - Course Structure Table")
        logger.info(f"  Tables: {len(page_76.tables)}")
        logger.info(f"  Text blocks: {len(page_76.text_blocks)}")

        if page_76.tables:
            table = page_76.tables[0]
            logger.info(f"\n  Table Details:")
            logger.info(f"    Headers: {table.headers}")
            logger.info(f"    Rows: {len(table.rows)}")
            logger.info(f"    Markdown length: {len(table.markdown)} chars")
            logger.info(f"    Sample row: {table.rows[1] if len(table.rows) > 1 else 'N/A'}")

    # Test page with policies (page 10 - Attendance policy)
    page_10 = parser.get_page(10)
    if page_10:
        logger.info(f"\nPage 10 - Policy Content")
        logger.info(f"  Tables: {len(page_10.tables)}")
        logger.info(f"  Text blocks: {len(page_10.text_blocks)}")

        if page_10.text_blocks:
            logger.info(f"\n  Sample text blocks:")
            for i, block in enumerate(page_10.text_blocks[:3]):
                logger.info(f"    Block {i+1} ({block.block_type}): {block.content[:100]}...")

    # Test pages with multiple tables
    logger.info("\n" + "=" * 80)
    logger.info("PAGES WITH MULTIPLE TABLES")
    logger.info("=" * 80)

    multi_table_pages = [p for p in pages if len(p.tables) > 1]
    logger.info(f"\nPages with multiple tables: {len(multi_table_pages)}")

    for page in multi_table_pages[:5]:
        logger.info(f"  Page {page.page_number}: {len(page.tables)} tables")

    # Test table extraction quality
    logger.info("\n" + "=" * 80)
    logger.info("TABLE EXTRACTION QUALITY")
    logger.info("=" * 80)

    all_tables = [table for page in pages for table in page.tables]
    logger.info(f"\nTotal tables extracted: {len(all_tables)}")

    # Check table completeness
    valid_tables = [t for t in all_tables if len(t.rows) > 1 and len(t.headers) > 0]
    logger.info(f"Tables with headers and data: {len(valid_tables)}")
    logger.info(f"Table completeness: {len(valid_tables) / len(all_tables) * 100:.1f}%")

    # Check table sizes
    table_sizes = [len(t.rows) for t in all_tables]
    logger.info(f"\nTable size statistics:")
    logger.info(f"  Min rows: {min(table_sizes)}")
    logger.info(f"  Max rows: {max(table_sizes)}")
    logger.info(f"  Avg rows: {sum(table_sizes) / len(table_sizes):.1f}")

    # Test text extraction quality
    logger.info("\n" + "=" * 80)
    logger.info("TEXT EXTRACTION QUALITY")
    logger.info("=" * 80)

    all_text_blocks = [block for page in pages for block in page.text_blocks]
    logger.info(f"\nTotal text blocks: {len(all_text_blocks)}")

    # Check text block lengths
    text_lengths = [len(block.content) for block in all_text_blocks]
    if text_lengths:
        logger.info(f"\nText block length statistics:")
        logger.info(f"  Min length: {min(text_lengths)} chars")
        logger.info(f"  Max length: {max(text_lengths)} chars")
        logger.info(f"  Avg length: {sum(text_lengths) / len(text_lengths):.1f} chars")
    else:
        logger.info(f"\nNo text blocks found (this is expected if JSON only contains tables)")

    # Check headings
    headings = [b for b in all_text_blocks if b.block_type == 'heading']
    logger.info(f"\nHeadings found: {len(headings)}")
    if headings:
        logger.info(f"  Sample headings:")
        for heading in headings[:5]:
            logger.info(f"    - {heading.content[:80]}")

    logger.info("\n" + "=" * 80)
    logger.info("PARSER TEST COMPLETE")
    logger.info("=" * 80)

    # Validation checks
    logger.info("\nValidation:")
    checks = [
        (stats['total_pages'] == 121, f"✓ All 121 pages loaded" if stats['total_pages'] == 121 else f"✗ Expected 121 pages, got {stats['total_pages']}"),
        (stats['total_tables'] > 70, f"✓ Extracted {stats['total_tables']} tables (>70)" if stats['total_tables'] > 70 else f"✗ Expected >70 tables, got {stats['total_tables']}"),
        (stats['total_text_blocks'] > 100, f"✓ Extracted {stats['total_text_blocks']} text blocks (>100)" if stats['total_text_blocks'] > 100 else f"✗ Expected >100 text blocks, got {stats['total_text_blocks']}"),
        (len(valid_tables) / len(all_tables) > 0.8, f"✓ {len(valid_tables) / len(all_tables) * 100:.1f}% tables complete" if len(valid_tables) / len(all_tables) > 0.8 else f"✗ Only {len(valid_tables) / len(all_tables) * 100:.1f}% tables complete"),
    ]

    all_passed = True
    for passed, message in checks:
        logger.info(f"  {message}")
        if not passed:
            all_passed = False

    if all_passed:
        logger.info("\n✅ All validation checks passed!")
        return 0
    else:
        logger.error("\n❌ Some validation checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
