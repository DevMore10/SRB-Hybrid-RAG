"""
Extract committee headings by looking at table content.

Since headings appear empty, we'll identify committees from table headers.
"""

import json
import re
from pathlib import Path
from loguru import logger


def main():
    """Extract committees from table content."""
    json_path = Path("d:/SRB/data/processed/SRB.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    logger.info(f"\n{'='*80}")
    logger.info(f"EXTRACTING COMMITTEES FROM TABLE CONTENT")
    logger.info(f"{'='*80}\n")

    # Focus on pages 31-32 where we saw multiple committee tables
    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        if page_num not in [31, 32]:
            continue

        logger.info(f"\n--- PAGE {page_num} ---\n")
        items = page.get("items", [])
        tables = [item for item in items if item.get("type") == "table"]

        logger.info(f"Found {len(tables)} tables on page {page_num}\n")

        for table_idx, table in enumerate(tables):
            rows = table.get("rows", [])

            if len(rows) < 2:
                continue

            # Look at first row to identify committee
            first_row = rows[0]
            header_text = " ".join(str(cell) for cell in first_row)

            # Clean up the text
            header_text = re.sub(r'<br/?>', ' ', header_text)
            header_text = re.sub(r'\s+', ' ', header_text).strip()

            logger.info(f"Table {table_idx + 1}:")
            logger.info(f"  Header: {header_text[:150]}...")
            logger.info(f"  Rows: {len(rows)}")

            # Try to identify committee type from context
            if "University Level" in header_text or "Name" in header_text:
                # Look at the table structure to infer committee
                logger.info(f"  Type: Likely committee table")

                # Show second row as sample
                if len(rows) > 1:
                    second_row = rows[1]
                    sample = " | ".join(str(cell)[:30] for cell in second_row[:3])
                    logger.info(f"  Sample row: {sample}")

            logger.info("")

    return 0


if __name__ == "__main__":
    main()
