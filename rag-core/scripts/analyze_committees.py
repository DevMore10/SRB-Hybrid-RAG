"""
Analyze committee data from SRB JSON (pages 31-37).

Extracts committee names, members, and roles.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger


def main():
    """Analyze committee data."""
    json_path = Path("d:/SRB/data/processed/SRB.json")

    if not json_path.exists():
        logger.error(f"JSON file not found: {json_path}")
        return 1

    logger.info(f"Loading {json_path}...")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Focus on pages 31-37 (committee pages)
    target_pages = range(31, 38)

    logger.info(f"\n{'='*80}")
    logger.info(f"ANALYZING COMMITTEE PAGES (31-37)")
    logger.info(f"{'='*80}\n")

    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        if page_num not in target_pages:
            continue

        logger.info(f"\n--- PAGE {page_num} ---")

        items = page.get("items", [])

        # Show all item types on this page
        for item in items:
            item_type = item.get("type", "unknown")

            if item_type == "table":
                logger.info(f"\n  [TABLE]")
                rows = item.get("rows", [])
                logger.info(f"    Rows: {len(rows)}")

                # Show first few rows to understand structure
                for i, row in enumerate(rows[:5]):
                    logger.info(f"    Row {i}: {row}")

                if len(rows) > 5:
                    logger.info(f"    ... ({len(rows) - 5} more rows)")

            elif item_type == "text":
                text_content = item.get("text", "")
                if text_content.strip():
                    logger.info(f"\n  [TEXT] {text_content[:200]}...")

            elif item_type == "heading":
                heading_text = item.get("text", "")
                logger.info(f"\n  [HEADING] {heading_text}")

    logger.info(f"\n{'='*80}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
