"""
Test if row 0 extraction works properly.
"""

import json
import re
from pathlib import Path
from loguru import logger


def test_extraction():
    json_path = Path("d:/SRB/data/processed/SRB.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for page in data.get("pages", []):
        if page.get("page") == 31:
            tables = [item for item in page.get("items", []) if item.get("type") == "table"]
            if len(tables) >= 2:
                table = tables[1]  # Table 2
                rows = table.get("rows", [])

                logger.info("Testing Row 0 parsing:\n")

                row = rows[0]

                # Simulate parser logic
                if len(row) >= 5:
                    name = str(row[1]).strip()
                    designation = str(row[2]).strip()

                    logger.info(f"Raw name: {repr(name)}")
                    logger.info(f"Raw designation: {repr(designation)}\n")

                    # Handle header+data combined rows
                    if "<br/>" in name or "<br>" in name:
                        parts = re.split(r'<br/?>', name)
                        logger.info(f"Name parts: {parts}")
                        name = next((p.strip() for p in reversed(parts) if p.strip() and p.strip().lower() not in ["name", "1.", "2.", "3."]), name)
                        logger.info(f"Extracted name: {name}\n")

                    if "<br/>" in designation or "<br>" in designation:
                        parts = re.split(r'<br/?>', designation)
                        logger.info(f"Designation parts: {parts}")
                        designation = next((p.strip() for p in reversed(parts) if p.strip() and p.strip().lower() not in ["designation", ""]), designation)
                        logger.info(f"Extracted designation: {designation}\n")

                    # Final clean
                    name = re.sub(r'<br/?>', ' ', name)
                    name = re.sub(r'\s+', ' ', name).strip()
                    designation = re.sub(r'<br/?>', ' ', designation)
                    designation = re.sub(r'\s+', ' ', designation).strip()

                    logger.info(f"Final name: {name}")
                    logger.info(f"Final designation: {designation}")
                    logger.info(f"Is chairperson?: {'YES' if 'chair' in designation.lower() else 'NO'}")

    return 0


if __name__ == "__main__":
    test_extraction()
