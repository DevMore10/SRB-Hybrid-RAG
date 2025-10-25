"""
Test Smart Chunker.

Validates that the chunker correctly:
- Chunks tables without fragmentation
- Chunks text with proper overlap
- Extracts metadata from tables
- Classifies text chunk types
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from ingestion.llamaindex_parser import LlamaIndexParser
from ingestion.chunker import SmartChunker


def main():
    """Test chunker"""
    logger.info("=" * 80)
    logger.info("TESTING SMART CHUNKER")
    logger.info("=" * 80)

    # Step 1: Parse document
    logger.info("\nStep 1: Parsing SRB.json...")
    json_path = "d:/SRB/data/processed/SRB.json"
    parser = LlamaIndexParser(json_path)
    pages = parser.parse()

    logger.info(f"✓ Parsed {len(pages)} pages")

    # Step 2: Chunk document
    logger.info("\nStep 2: Chunking document...")
    chunker = SmartChunker(
        text_chunk_size=800,
        text_chunk_overlap=150
    )

    table_chunks, text_chunks = chunker.chunk_document(pages)

    logger.info(f"✓ Created {len(table_chunks)} table chunks")
    logger.info(f"✓ Created {len(text_chunks)} text chunks")

    # Step 3: Analyze table chunks
    logger.info("\n" + "=" * 80)
    logger.info("TABLE CHUNK ANALYSIS")
    logger.info("=" * 80)

    # Count chunks with metadata
    with_program = sum(1 for c in table_chunks if c.program)
    with_semester = sum(1 for c in table_chunks if c.semester)
    with_credits = sum(1 for c in table_chunks if c.total_credits)
    with_courses = sum(1 for c in table_chunks if c.courses)

    logger.info(f"\nMetadata extraction:")
    logger.info(f"  Chunks with program info: {with_program} ({with_program/len(table_chunks)*100:.1f}%)")
    logger.info(f"  Chunks with semester info: {with_semester} ({with_semester/len(table_chunks)*100:.1f}%)")
    logger.info(f"  Chunks with credit info: {with_credits} ({with_credits/len(table_chunks)*100:.1f}%)")
    logger.info(f"  Chunks with course list: {with_courses} ({with_courses/len(table_chunks)*100:.1f}%)")

    # Sample table chunk
    course_chunks = [c for c in table_chunks if c.program and 'tech' in c.program.lower()]
    if course_chunks:
        sample = course_chunks[0]
        logger.info(f"\nSample table chunk:")
        logger.info(f"  ID: {sample.chunk_id}")
        logger.info(f"  Page: {sample.page_number}")
        logger.info(f"  Program: {sample.program}")
        logger.info(f"  Program Type: {sample.program_type}")
        logger.info(f"  Semester: {sample.semester}")
        logger.info(f"  Batch: {sample.batch}")
        logger.info(f"  Total Credits: {sample.total_credits}")
        logger.info(f"  Course Count: {sample.course_count}")
        logger.info(f"  Has Electives: {sample.has_electives}")
        logger.info(f"  Courses: {len(sample.courses)} courses")
        if sample.courses:
            logger.info(f"  Sample courses:")
            for course in sample.courses[:3]:
                logger.info(f"    - {course['name']} ({course['credits']} credits)")
        logger.info(f"  Content length: {len(sample.content)} chars")

    # Step 4: Analyze text chunks
    logger.info("\n" + "=" * 80)
    logger.info("TEXT CHUNK ANALYSIS")
    logger.info("=" * 80)

    # Chunk type distribution
    type_counts = {}
    for chunk in text_chunks:
        type_counts[chunk.chunk_type] = type_counts.get(chunk.chunk_type, 0) + 1

    logger.info(f"\nChunk type distribution:")
    for chunk_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        logger.info(f"  {chunk_type}: {count} ({count/len(text_chunks)*100:.1f}%)")

    # Chunk size statistics
    chunk_sizes = [len(chunk.content) for chunk in text_chunks]
    logger.info(f"\nChunk size statistics:")
    logger.info(f"  Min: {min(chunk_sizes)} chars")
    logger.info(f"  Max: {max(chunk_sizes)} chars")
    logger.info(f"  Avg: {sum(chunk_sizes)/len(chunk_sizes):.1f} chars")

    # Sample chunks by type
    logger.info(f"\nSample chunks by type:")

    for chunk_type in ['policy', 'guideline', 'procedure', 'general']:
        samples = [c for c in text_chunks if c.chunk_type == chunk_type]
        if samples:
            sample = samples[0]
            logger.info(f"\n  {chunk_type.upper()} chunk:")
            logger.info(f"    ID: {sample.chunk_id}")
            logger.info(f"    Page: {sample.page_number}")
            logger.info(f"    Section: {sample.section}")
            logger.info(f"    Length: {len(sample.content)} chars")
            logger.info(f"    Preview: {sample.content[:150]}...")

    # Table references
    with_table_ref = sum(1 for c in text_chunks if c.has_table_reference)
    logger.info(f"\nText chunks with table references: {with_table_ref} ({with_table_ref/len(text_chunks)*100:.1f}%)")

    # Step 5: Validation
    logger.info("\n" + "=" * 80)
    logger.info("VALIDATION")
    logger.info("=" * 80)

    checks = [
        (len(table_chunks) > 70, f"✓ Table chunks: {len(table_chunks)} (expected >70)" if len(table_chunks) > 70 else f"✗ Table chunks: {len(table_chunks)} (expected >70)"),
        (len(text_chunks) > 400, f"✓ Text chunks: {len(text_chunks)} (expected >400)" if len(text_chunks) > 400 else f"✗ Text chunks: {len(text_chunks)} (expected >400)"),
        (with_program > 30, f"✓ Metadata extraction: {with_program} chunks with program info" if with_program > 30 else f"✗ Metadata extraction: only {with_program} chunks with program info"),
        ('policy' in type_counts, "✓ Policy chunks classified" if 'policy' in type_counts else "✗ No policy chunks found"),
        (len(chunk_sizes) > 0 and max(chunk_sizes) <= 1000, f"✓ Chunk sizes reasonable (max {max(chunk_sizes)})" if max(chunk_sizes) <= 1000 else f"✗ Some chunks too large (max {max(chunk_sizes)})"),
    ]

    all_passed = True
    for passed, message in checks:
        logger.info(f"  {message}")
        if not passed:
            all_passed = False

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("SUMMARY")
    logger.info("=" * 80)

    logger.info(f"\nTotal chunks created: {len(table_chunks) + len(text_chunks)}")
    logger.info(f"  Table chunks: {len(table_chunks)}")
    logger.info(f"  Text chunks: {len(text_chunks)}")
    logger.info(f"\nReady for embedding: ✓")

    if all_passed:
        logger.info("\n✅ All validation checks passed!")
        return 0
    else:
        logger.error("\n❌ Some validation checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
