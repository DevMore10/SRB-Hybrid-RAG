"""
Test policy parser.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from graph.policy_parser import PolicyParser


def main():
    """Test policy parser."""
    logger.info("=" * 80)
    logger.info("TESTING POLICY PARSER")
    logger.info("=" * 80)

    # Initialize parser
    parser = PolicyParser()

    # Parse policies from SRB.txt
    text_path = "d:/SRB/data/processed/SRB.txt"
    policies = parser.parse_policies_from_srb_text(text_path)

    logger.info(f"\n✓ Parsed {len(policies)} policies")

    # Display stats
    stats = parser.get_stats()
    logger.info("\nPolicy Statistics:")
    logger.info(f"  Total policies: {stats['total_policies']}")
    logger.info(f"\nCategories:")
    for category, count in sorted(stats['categories'].items(), key=lambda x: x[1], reverse=True):
        logger.info(f"  {category}: {count}")

    # Display first 5 policies
    logger.info("\n" + "=" * 80)
    logger.info("SAMPLE POLICIES (First 5)")
    logger.info("=" * 80)

    for i, policy in enumerate(policies[:5], 1):
        logger.info(f"\n{i}. {policy.name}")
        logger.info(f"   Section: {policy.section}")
        logger.info(f"   Category: {policy.category}")
        logger.info(f"   Applies to: {policy.applies_to}")
        logger.info(f"   Page: {policy.page_number}")
        logger.info(f"   Description: {policy.description[:150]}...")
        logger.info(f"   Content length: {len(policy.content)} chars")

    return 0


if __name__ == "__main__":
    sys.exit(main())
