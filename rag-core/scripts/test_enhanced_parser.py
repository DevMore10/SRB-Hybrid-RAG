"""
Test script to compare standard vs enhanced parser.
Shows how many more courses the enhanced parser captures.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from graph.builder import GraphBuilder
from graph.builder_enhanced import EnhancedGraphBuilder

# Mock Neo4j manager for testing (no actual DB operations)
class MockNeo4jManager:
    def merge_node(self, *args, **kwargs):
        pass
    def create_relationship(self, *args, **kwargs):
        pass

def test_parsers():
    json_path = Path(__file__).parent.parent.parent / "data" / "processed" / "SRB.json"

    print("=" * 80)
    print("PARSER COMPARISON TEST")
    print("=" * 80)
    print()

    # Test standard builder
    print("[STANDARD] Testing Standard Parser...")
    standard_builder = GraphBuilder(MockNeo4jManager())

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    pages = data['pages']
    standard_courses = []
    standard_tables = 0

    for page in pages:
        items = page.get('items', [])
        tables = [item for item in items if item.get('type') == 'table']
        for table in tables:
            courses = standard_builder.parse_course_table(table, page['page'])
            if courses:
                standard_courses.extend(courses)
                standard_tables += 1

    print(f"  Tables parsed: {standard_tables}")
    print(f"  Courses found: {len(standard_courses)}")
    print(f"  Programs found: {len(standard_builder.programs)}")
    print()

    # Test enhanced builder
    print("[ENHANCED] Testing Enhanced Parser...")
    enhanced_builder = EnhancedGraphBuilder(MockNeo4jManager())

    enhanced_courses = []
    enhanced_tables = 0
    continuation_tables = 0

    for page in pages:
        items = page.get('items', [])
        tables = [item for item in items if item.get('type') == 'table']
        for table in tables:
            rows = table.get("rows", [])
            if not rows:
                continue

            header_text = " ".join(str(cell) for cell in rows[0])
            is_continuation = enhanced_builder.is_continuation_table(header_text)

            courses = enhanced_builder.parse_course_table(table, page['page'], is_continuation=is_continuation)
            if courses:
                enhanced_courses.extend(courses)
                enhanced_tables += 1
                if is_continuation:
                    continuation_tables += 1

    print(f"  Tables parsed: {enhanced_tables} ({continuation_tables} continuation tables)")
    print(f"  Courses found: {len(enhanced_courses)}")
    print(f"  Programs found: {len(enhanced_builder.programs)}")
    print()

    # Show improvement
    print("=" * 80)
    print("IMPROVEMENT ANALYSIS")
    print("=" * 80)
    print(f"Tables:  {standard_tables} -> {enhanced_tables} (+{enhanced_tables - standard_tables}, {continuation_tables} continuation)")
    print(f"Courses: {len(standard_courses)} -> {len(enhanced_courses)} (+{len(enhanced_courses) - len(standard_courses)})")
    print(f"Improvement: {(len(enhanced_courses) - len(standard_courses)) / len(standard_courses) * 100:.1f}% more courses")
    print()

    # Show semester distribution
    print("=" * 80)
    print("SEMESTER DISTRIBUTION (Enhanced Parser)")
    print("=" * 80)

    semester_counts = {}
    for course in enhanced_courses:
        sem = course.semester
        semester_counts[sem] = semester_counts.get(sem, 0) + 1

    for sem in sorted(semester_counts.keys()):
        print(f"  {sem}: {semester_counts[sem]} courses")

if __name__ == "__main__":
    test_parsers()
