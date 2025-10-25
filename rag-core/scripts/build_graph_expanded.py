"""
Build Expanded Knowledge Graph with People and Committees.

This script extends the base graph with:
- Person nodes (Faculty, Staff, Leadership)
- Committee nodes
- Relationships (CHAIRS, MEMBER_OF, REPORTS_TO)
"""

import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config import get_settings
from storage.neo4j_client import Neo4jManager
from graph.builder_enhanced import EnhancedGraphBuilder
from graph.committee_parser import CommitteeParser
from graph.location_parser import LocationParser
from graph.policy_parser import PolicyParser
from graph.scholarship_parser import ScholarshipParser
from graph.schema import NodeLabel, RelationType


def main():
    """Build expanded knowledge graph."""
    logger.info("=" * 80)
    logger.info("BUILDING EXPANDED KNOWLEDGE GRAPH")
    logger.info("=" * 80)

    # Load settings
    settings = get_settings()

    # Connect to Neo4j
    logger.info("\nConnecting to Neo4j...")
    neo4j_manager = Neo4jManager(
        uri=settings.neo4j_uri,
        username=settings.neo4j_username,
        password=settings.neo4j_password,
        database=settings.neo4j_database,
    )

    try:
        neo4j_manager.verify_connectivity()
        logger.info("Neo4j connection successful")
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
        return 1

    # Get current graph stats
    logger.info("\nCurrent graph state:")
    stats = neo4j_manager.get_graph_stats()
    logger.info(f"  Total nodes: {stats.get('total_nodes', 0)}")
    logger.info(f"  Total relationships: {stats.get('total_relationships', 0)}")

    # Load JSON data
    json_path = Path("d:/SRB/data/processed/SRB.json")
    logger.info(f"\nLoading {json_path}...")

    if not json_path.exists():
        logger.error(f"JSON file not found: {json_path}")
        return 1

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    logger.info(f"Loaded {len(data.get('pages', []))} pages")

    # Parse people and committees from pages 31-37
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 1: EXTRACTING PEOPLE & COMMITTEES")
    logger.info("=" * 80)

    committee_parser = CommitteeParser()

    # Identify committee names from headings
    committee_context = None

    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        # Focus on committee pages (31-37)
        if page_num not in range(31, 38):
            continue

        logger.info(f"\nProcessing page {page_num}...")
        items = page.get("items", [])

        # Track committee name from headings
        for item in items:
            item_type = item.get("type", "")

            if item_type == "heading":
                heading_text = item.get("text", "")
                committee_name = committee_parser.extract_committee_name(heading_text)
                if committee_name:
                    committee_context = committee_name
                    logger.info(f"  Found committee: {committee_name}")

            elif item_type == "table":
                # Parse table
                people, committee = committee_parser.parse_committee_table(
                    item,
                    page_num,
                    committee_context
                )

                if people:
                    logger.info(f"    Extracted {len(people)} people from table")
                if committee:
                    logger.info(f"    Committee: {committee.name}")

                # Reset context after parsing table
                if committee:
                    committee_context = None

    # Parse leadership table from page 37
    logger.info("\nProcessing leadership table (Page 37)...")
    for page in data.get("pages", []):
        if page.get("page", 0) == 37:
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]

            if tables:
                # Last table on page 37 is leadership
                leadership_table = tables[-1]
                leadership = committee_parser.parse_leadership_table(
                    leadership_table,
                    37
                )
                logger.info(f"  Extracted {len(leadership)} leadership members")

    # Identify reporting relationships
    logger.info("\nIdentifying reporting relationships...")
    committee_parser.identify_reporting_relationships()

    # Display stats
    stats = committee_parser.get_stats()
    logger.info("\n" + "=" * 80)
    logger.info("EXTRACTION SUMMARY")
    logger.info("=" * 80)
    logger.info(f"  People: {stats['people']}")
    logger.info(f"  Committees: {stats['committees']}")
    logger.info(f"  Relationships: {stats['relationships']}")

    # Create nodes in Neo4j
    logger.info("\n" + "=" * 80)
    logger.info("CREATING NODES IN NEO4J")
    logger.info("=" * 80)

    # Create Person nodes
    logger.info(f"\nCreating {len(committee_parser.people)} Person nodes...")
    for person in committee_parser.people:
        neo4j_manager.merge_node(NodeLabel.PERSON, person.to_dict(), ["id"])
    logger.info("  Done")

    # Create Committee nodes
    logger.info(f"\nCreating {len(committee_parser.committees)} Committee nodes...")
    for committee in committee_parser.committees:
        neo4j_manager.merge_node(NodeLabel.COMMITTEE, committee.to_dict(), ["id"])
    logger.info("  Done")

    # Create relationships
    logger.info("\n" + "=" * 80)
    logger.info("CREATING RELATIONSHIPS")
    logger.info("=" * 80)

    rel_counts = {"CHAIRS": 0, "MEMBER_OF": 0, "REPORTS_TO": 0}

    for person_id, rel_type, target_id in committee_parser.relationships:
        if rel_type == "CHAIRS":
            neo4j_manager.create_relationship(
                NodeLabel.PERSON,
                person_id,
                RelationType.CHAIRS,
                NodeLabel.COMMITTEE,
                target_id
            )
            rel_counts["CHAIRS"] += 1

        elif rel_type == "MEMBER_OF":
            neo4j_manager.create_relationship(
                NodeLabel.PERSON,
                person_id,
                RelationType.MEMBER_OF,
                NodeLabel.COMMITTEE,
                target_id
            )
            rel_counts["MEMBER_OF"] += 1

        elif rel_type == "REPORTS_TO":
            # Person -> Person relationship
            neo4j_manager.create_relationship(
                NodeLabel.PERSON,
                person_id,
                RelationType.REPORTS_TO,
                NodeLabel.PERSON,
                target_id
            )
            rel_counts["REPORTS_TO"] += 1

    logger.info(f"\nRelationships created:")
    for rel_type, count in rel_counts.items():
        logger.info(f"  {rel_type}: {count}")

    # Parse locations and contacts from page 36
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 2: EXTRACTING LOCATIONS & CONTACTS")
    logger.info("=" * 80)

    location_parser = LocationParser()

    for page in data.get("pages", []):
        page_num = page.get("page", 0)

        # Page 36 contains emergency contacts
        if page_num != 36:
            continue

        logger.info(f"\nProcessing page {page_num}...")
        items = page.get("items", [])

        for item in items:
            if item.get("type") == "table":
                locations, contacts = location_parser.parse_emergency_contacts_table(
                    item,
                    page_num
                )

                if locations:
                    logger.info(f"  Extracted {len(locations)} locations")
                if contacts:
                    logger.info(f"  Extracted {len(contacts)} contacts")

    # Display location stats
    location_stats = location_parser.get_stats()
    logger.info("\nLocation extraction summary:")
    logger.info(f"  Locations: {location_stats['locations']}")
    logger.info(f"  Contacts: {location_stats['contacts']}")
    logger.info(f"  Relationships: {location_stats['relationships']}")

    # Create Location nodes
    logger.info(f"\nCreating {len(location_parser.locations)} Location nodes...")
    for location in location_parser.locations:
        neo4j_manager.merge_node(NodeLabel.LOCATION, location.to_dict(), ["id"])
    logger.info("  Done")

    # Create Contact nodes
    logger.info(f"\nCreating {len(location_parser.contacts)} Contact nodes...")
    for contact in location_parser.contacts:
        neo4j_manager.merge_node(NodeLabel.CONTACT, contact.to_dict(), ["id"])
    logger.info("  Done")

    # Create HAS_CONTACT relationships
    logger.info(f"\nCreating {len(location_parser.relationships)} HAS_CONTACT relationships...")
    for location_id, rel_type, contact_id in location_parser.relationships:
        neo4j_manager.create_relationship(
            NodeLabel.LOCATION,
            location_id,
            RelationType.HAS_CONTACT,
            NodeLabel.CONTACT,
            contact_id
        )
    logger.info("  Done")

    # Parse policies from SRB.txt
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 3: EXTRACTING POLICIES")
    logger.info("=" * 80)

    policy_parser = PolicyParser()
    text_path = Path("d:/SRB/data/processed/SRB.txt")

    logger.info(f"\nParsing policies from {text_path}...")
    policies = policy_parser.parse_policies_from_srb_text(str(text_path))

    # Display policy stats
    policy_stats = policy_parser.get_stats()
    logger.info("\nPolicy extraction summary:")
    logger.info(f"  Policies: {policy_stats['total_policies']}")
    logger.info(f"  Categories: {len(policy_stats['categories'])}")
    for category, count in sorted(policy_stats['categories'].items(), key=lambda x: x[1], reverse=True):
        logger.info(f"    {category}: {count}")

    # Create Policy nodes
    logger.info(f"\nCreating {len(policies)} Policy nodes...")
    for policy in policies:
        neo4j_manager.merge_node(NodeLabel.POLICY, policy.to_dict(), ["id"])
    logger.info("  Done")

    # Parse scholarships from SRB.txt
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 4: EXTRACTING SCHOLARSHIPS")
    logger.info("=" * 80)

    scholarship_parser = ScholarshipParser()

    logger.info(f"\nParsing scholarships from {text_path}...")
    scholarships = scholarship_parser.parse_scholarships_from_text(str(text_path))

    # Display scholarship stats
    scholarship_stats = scholarship_parser.get_stats()
    logger.info("\nScholarship extraction summary:")
    logger.info(f"  Scholarships: {scholarship_stats['total_scholarships']}")
    logger.info(f"  Types: {len(scholarship_stats['types'])}")
    for stype, count in sorted(scholarship_stats['types'].items()):
        logger.info(f"    {stype}: {count}")
    logger.info(f"  Providers: {len(scholarship_stats['providers'])}")
    for provider, count in sorted(scholarship_stats['providers'].items()):
        logger.info(f"    {provider}: {count}")

    # Create Scholarship nodes
    logger.info(f"\nCreating {len(scholarships)} Scholarship nodes...")
    for scholarship in scholarships:
        neo4j_manager.merge_node(NodeLabel.SCHOLARSHIP, scholarship.to_dict(), ["id"])
    logger.info("  Done")

    # Get final graph stats
    logger.info("\n" + "=" * 80)
    logger.info("FINAL GRAPH STATE")
    logger.info("=" * 80)

    final_stats = neo4j_manager.get_graph_stats()
    logger.info(f"\nTotal nodes: {final_stats.get('total_nodes', 0)}")
    logger.info(f"Total relationships: {final_stats.get('total_relationships', 0)}")

    if final_stats.get('total_nodes', 0) > 0:
        logger.info("\nNode breakdown:")
        for label, count in final_stats.get('nodes', {}).items():
            logger.info(f"  {label}: {count}")

    if final_stats.get('total_relationships', 0) > 0:
        logger.info("\nRelationship breakdown:")
        for rel_type, count in final_stats.get('relationships', {}).items():
            logger.info(f"  {rel_type}: {count}")

    # Export graph
    logger.info("\n" + "=" * 80)
    logger.info("EXPORTING GRAPH")
    logger.info("=" * 80)

    export_path = settings.graph_export_path
    logger.info(f"\nExporting to {export_path}...")
    neo4j_manager.export_to_cypher(export_path)
    logger.info(f"  Graph exported successfully")

    # Close connection
    neo4j_manager.close()

    logger.info("\n" + "=" * 80)
    logger.info("GRAPH EXPANSION COMPLETE!")
    logger.info("=" * 80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
