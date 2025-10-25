"""
Find all committee mentions in SRB pages 31-37.

Identifies committee names from headings and extracts their member tables.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger


def main():
    """Find all committees."""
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
    logger.info(f"FINDING ALL COMMITTEES (PAGES 31-37)")
    logger.info(f"{'='*80}\n")

    committees_found = []

    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        if page_num not in target_pages:
            continue

        items = page.get("items", [])

        # Look for headings that might indicate committees
        for i, item in enumerate(items):
            item_type = item.get("type", "")

            if item_type == "heading":
                heading_text = item.get("text", "").strip()

                # Skip empty headings
                if not heading_text:
                    continue

                # Check if this looks like a committee heading
                committee_keywords = [
                    "committee", "squad", "ragging", "complaint",
                    "grievance", "disciplinary", "women", "student",
                    "internal", "anti"
                ]

                if any(keyword in heading_text.lower() for keyword in committee_keywords):
                    # Look ahead to see if there's a table after this heading
                    has_table = False
                    table_rows = 0

                    if i + 1 < len(items) and items[i + 1].get("type") == "table":
                        has_table = True
                        table_rows = len(items[i + 1].get("rows", []))

                    committees_found.append({
                        "page": page_num,
                        "heading": heading_text,
                        "has_table": has_table,
                        "table_rows": table_rows
                    })

                    logger.info(f"Page {page_num}: {heading_text}")
                    if has_table:
                        logger.info(f"  -> Has table with {table_rows} rows")
                    else:
                        logger.info(f"  -> No table found")
                    logger.info("")

    logger.info(f"\n{'='*80}")
    logger.info(f"SUMMARY")
    logger.info(f"{'='*80}\n")
    logger.info(f"Total committees found: {len(committees_found)}")
    logger.info(f"\nCommittees with member tables:")

    for comm in committees_found:
        if comm["has_table"]:
            logger.info(f"  - Page {comm['page']}: {comm['heading']} ({comm['table_rows']} rows)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
