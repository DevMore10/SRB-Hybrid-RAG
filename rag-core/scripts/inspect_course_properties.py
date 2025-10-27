"""
Inspect what properties Course nodes actually have.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import GraphRetriever

def main():
    """Inspect course properties"""
    print("Inspecting Course Node Properties")
    print("="*80)

    # Load environment
    load_dotenv()

    # Initialize graph retriever
    graph = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    print("\n1. Get sample course with all properties")
    print("-"*80)

    query = "MATCH (c:Course) RETURN c LIMIT 5"
    with graph.driver.session() as session:
        result = session.run(query)
        records = list(result)

        for i, record in enumerate(records, 1):
            course = record['c']
            print(f"\nCourse {i}:")
            print(f"  Properties: {dict(course)}")

    print("\n2. Get all unique property keys for Course nodes")
    print("-"*80)

    query = """
    MATCH (c:Course)
    WITH c LIMIT 100
    UNWIND keys(c) AS key
    RETURN DISTINCT key, count(*) as count
    ORDER BY count DESC
    """
    with graph.driver.session() as session:
        result = session.run(query)
        records = list(result)

        print("Property keys found in Course nodes:")
        for record in records:
            print(f"  - {record['key']}: appears in {record['count']} courses")

    print("\n3. Search for courses containing 'comp' or '6721' in any property")
    print("-"*80)

    query = """
    MATCH (c:Course)
    WHERE
        toLower(toString(c.name)) CONTAINS 'comp' OR
        toLower(toString(c.name)) CONTAINS '6721' OR
        toLower(toString(c.id)) CONTAINS 'comp' OR
        toLower(toString(c.id)) CONTAINS '6721'
    RETURN c
    LIMIT 10
    """
    with graph.driver.session() as session:
        result = session.run(query)
        records = list(result)

        if records:
            print(f"Found {len(records)} courses matching 'comp' or '6721':")
            for record in records:
                course = dict(record['c'])
                print(f"  - {course}")
        else:
            print("No courses found matching 'comp' or '6721'")

    # Close
    graph.close()
    print("\n" + "="*80)
    print("Inspection completed!")


if __name__ == "__main__":
    main()
