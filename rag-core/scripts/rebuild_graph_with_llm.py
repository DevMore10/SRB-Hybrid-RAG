"""
Rebuild Neo4j knowledge graph using LLM-based extraction.

This script:
1. Fetches all chunks from Qdrant vector database
2. Uses Gemini 2.5 Pro to extract entities and relationships
3. Rebuilds the Neo4j knowledge graph with richer data
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from loguru import logger
from qdrant_client import QdrantClient
from graph.llm_graph_builder import LLMGraphBuilder

# Configure logger
logger.remove()
logger.add(sys.stdout, level="INFO")


def fetch_chunks_from_qdrant(
    qdrant_url: str,
    qdrant_api_key: str,
    limit: int = None
) -> list:
    """
    Fetch text chunks from Qdrant vector database.

    Args:
        qdrant_url: Qdrant connection URL
        qdrant_api_key: Qdrant API key
        limit: Maximum number of chunks to fetch (None = all)

    Returns:
        List of chunks with content and metadata
    """
    client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)

    chunks = []

    # Fetch from text chunks collection
    logger.info("Fetching text chunks from Qdrant...")
    offset = None
    batch_size = 100

    while True:
        results = client.scroll(
            collection_name="srb_text_chunks",
            limit=batch_size,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        points, next_offset = results

        if not points:
            break

        for point in points:
            chunk = {
                "content": point.payload.get("content", ""),
                "page_number": point.payload.get("page_number"),
                "chunk_type": point.payload.get("chunk_type", "text")
            }
            chunks.append(chunk)

        if limit and len(chunks) >= limit:
            chunks = chunks[:limit]
            break

        if next_offset is None:
            break

        offset = next_offset

    logger.info(f"Fetched {len(chunks)} text chunks")

    # Fetch from table chunks collection
    logger.info("Fetching table chunks from Qdrant...")
    offset = None

    while True:
        results = client.scroll(
            collection_name="srb_course_tables",
            limit=batch_size,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        points, next_offset = results

        if not points:
            break

        for point in points:
            chunk = {
                "content": point.payload.get("content", ""),
                "page_number": point.payload.get("page_number"),
                "chunk_type": "table"
            }
            chunks.append(chunk)

        if limit and len(chunks) >= limit:
            chunks = chunks[:limit]
            break

        if next_offset is None:
            break

        offset = next_offset

    logger.info(f"Total chunks: {len(chunks)} (text + tables)")

    return chunks


def clear_existing_graph(builder: LLMGraphBuilder):
    """
    Clear existing LLM-extracted nodes from the graph.

    Args:
        builder: LLM graph builder instance
    """
    logger.warning("Clearing existing LLM-extracted nodes...")

    with builder.driver.session() as session:
        # Delete LLM-extracted nodes
        query = """
        MATCH (n)
        WHERE n.extraction_method = 'llm'
        DETACH DELETE n
        """
        result = session.run(query)
        summary = result.consume()

        logger.info(f"Deleted {summary.counters.nodes_deleted} nodes")
        logger.info(f"Deleted {summary.counters.relationships_deleted} relationships")


def main():
    """Rebuild knowledge graph using LLM extraction"""
    print("="*80)
    print("REBUILDING KNOWLEDGE GRAPH WITH LLM EXTRACTION")
    print("="*80)

    load_dotenv()

    # Configuration
    LIMIT_CHUNKS = int(os.getenv("REBUILD_LIMIT", "0")) or None
    CLEAR_EXISTING = os.getenv("CLEAR_EXISTING", "yes").lower() == "yes"

    if LIMIT_CHUNKS:
        logger.warning(f"REBUILD_LIMIT set to {LIMIT_CHUNKS} chunks (for testing)")
    else:
        logger.info("Processing ALL chunks from PDF")

    # Initialize LLM graph builder
    logger.info("Initializing LLM graph builder...")
    builder = LLMGraphBuilder(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
    )

    # Clear existing LLM-extracted nodes if requested
    if CLEAR_EXISTING:
        response = input("\nClear existing LLM-extracted nodes? (yes/no): ")
        if response.lower() == "yes":
            clear_existing_graph(builder)

    # Fetch chunks from Qdrant
    logger.info("\nFetching chunks from Qdrant...")
    chunks = fetch_chunks_from_qdrant(
        qdrant_url=os.getenv("QDRANT_URL"),
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        limit=LIMIT_CHUNKS
    )

    logger.info(f"Processing {len(chunks)} chunks...")

    # Build graph
    print("\n" + "="*80)
    print("EXTRACTING ENTITIES WITH GEMINI 2.5 PRO")
    print("="*80)
    print("This may take a while depending on PDF size...")
    print("Progress will be logged below.\n")

    stats = builder.build_graph_from_chunks(
        chunks,
        extract_courses=True,
        extract_programs=True,
        extract_policies=True
    )

    # Summary
    print("\n" + "="*80)
    print("REBUILD COMPLETE")
    print("="*80)
    print(f"\nStatistics:")
    print(f"  - Chunks processed: {stats['chunks_processed']}")
    print(f"  - Courses extracted: {stats['courses']}")
    print(f"  - Programs extracted: {stats['programs']}")
    print(f"  - Policies extracted: {stats['policies']}")

    print("\n" + "="*80)
    print("NEXT STEPS")
    print("="*80)
    print("""
1. Restart your backend to use the new graph:
   cd d:\\SRB\\rag-core\\api
   python -m uvicorn app:app --reload

2. Test queries that previously failed:
   - "courses provided in computer engineering semester 1"
   - "what are prerequisites for Data Structures"
   - "show me all elective courses"

3. Compare with old graph:
   - More accurate course-program relationships
   - Prerequisites properly linked
   - Richer metadata per entity
    """)

    builder.close()


if __name__ == "__main__":
    main()
