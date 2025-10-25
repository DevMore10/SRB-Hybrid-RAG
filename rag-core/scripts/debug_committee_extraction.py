"""
Debug committee extraction to see why we're only getting 1 committee.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from graph.committee_parser import CommitteeParser


def main():
    """Debug committee extraction."""
    json_path = Path("d:/SRB/data/processed/SRB.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    parser = CommitteeParser()

    logger.info("\n" + "=" * 80)
    logger.info("DEBUGGING COMMITTEE EXTRACTION")
    logger.info("=" * 80)

    # Process pages 31-32
    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        if page_num not in [31, 32]:
            continue

        logger.info(f"\n--- PAGE {page_num} ---\n")
        items = page.get("items", [])
        tables = [item for item in items if item.get("type") == "table"]

        for table_idx, table in enumerate(tables):
            rows = table.get("rows", [])
            if len(rows) < 2:
                continue

            logger.info(f"Table {table_idx + 1}:")

            # Parse with parser
            people, committee = parser.parse_committee_table(table, page_num)

            # Show what we found
            if len(people) > 0:
                first_person = people[0]
                logger.info(f"  First person: {first_person.name}")
                logger.info(f"  Designation: {first_person.designation}")

                # Check if chairperson
                if "chair" in first_person.designation.lower():
                    logger.info(f"  ^ This is a CHAIRPERSON")

                    # Try inference
                    inferred = parser.infer_committee_from_chairperson(first_person.name, page_num)
                    logger.info(f"  Inferred committee: {inferred}")

            if committee:
                logger.info(f"  Committee created: {committee.name}")
            else:
                logger.info(f"  NO COMMITTEE CREATED")

            logger.info(f"  People extracted: {len(people)}")
            logger.info("")

    logger.info("\n" + "=" * 80)
    logger.info(f"TOTALS")
    logger.info("=" * 80)
    logger.info(f"People: {len(parser.people)}")
    logger.info(f"Committees: {len(parser.committees)}")
    logger.info(f"\nCommittees found:")
    for comm in parser.committees:
        logger.info(f"  - {comm.name} (Page {comm.page_number})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
