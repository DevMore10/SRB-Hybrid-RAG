"""
Inspect exact row structure for table 2 on page 31.
"""

import json
from pathlib import Path
from loguru import logger


def main():
    json_path = Path("d:/SRB/data/processed/SRB.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for page in data.get("pages", []):
        if page.get("page") == 31:
            tables = [item for item in page.get("items", []) if item.get("type") == "table"]
            if len(tables) >= 2:
                table = tables[1]
                rows = table.get("rows", [])

                logger.info("Table 2, Page 31 - Row 0 details:\n")
                row0 = rows[0]
                for i, cell in enumerate(row0):
                    logger.info(f"Column {i}: {repr(cell)[:100]}")

                logger.info("\n\nExpected structure:")
                logger.info("Col 0: Serial/Name header")
                logger.info("Col 1: Name (Prof. Sangita Kher, I/c Dean...)")
                logger.info("Col 2: Designation (Chairperson)")
                logger.info("Col 3: Email")
                logger.info("Col 4: Contact")

    return 0


if __name__ == "__main__":
    main()
