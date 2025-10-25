"""
Show full table details to find chairpersons.
"""

import json
import re
from pathlib import Path
from loguru import logger


def main():
    """Show table details."""
    json_path = Path("d:/SRB/data/processed/SRB.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Look at table 2 on page 31
    for page in data.get("pages", []):
        if page.get("page") == 31:
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]

            if len(tables) >= 2:
                table = tables[1]  # Second table
                rows = table.get("rows", [])

                logger.info("Table 2 on Page 31 (all rows):\n")

                for i, row in enumerate(rows):
                    if len(row) >= 2:
                        name = str(row[0] if len(row) == 4 else row[1])
                        desig = str(row[1] if len(row) == 4 else row[2])

                        # Clean
                        name = re.sub(r'<br/?>', ' ', name)
                        desig = re.sub(r'<br/?>', ' ', desig)

                        logger.info(f"Row {i}: {name[:50]:<50} | {desig[:30]}")

    return 0


if __name__ == "__main__":
    main()
