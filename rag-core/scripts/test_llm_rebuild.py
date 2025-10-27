"""
Test LLM graph rebuild with just a few chunks (for verification).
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


def main():
    """Test LLM rebuild with 5 chunks"""
    print("="*80)
    print("TEST: LLM GRAPH REBUILD (5 chunks only)")
    print("="*80)

    load_dotenv()

    # Fetch 5 sample chunks
    client = QdrantClient(
        url=os.getenv("QDRANT_URL"),
        api_key=os.getenv("QDRANT_API_KEY")
    )

    logger.info("Fetching 5 sample chunks from Qdrant...")

    results = client.scroll(
        collection_name="srb_text_chunks",
        limit=5,
        with_payload=True,
        with_vectors=False
    )

    points, _ = results

    chunks = []
    for point in points:
        chunk = {
            "content": point.payload.get("content", ""),
            "page_number": point.payload.get("page_number")
        }
        chunks.append(chunk)

    logger.info(f"Fetched {len(chunks)} chunks")

    # Display chunks
    print("\nSample chunks to process:")
    for i, chunk in enumerate(chunks, 1):
        content_preview = chunk["content"][:100].replace("\n", " ")
        print(f"{i}. Page {chunk['page_number']}: {content_preview}...")

    # Initialize builder
    logger.info("\nInitializing LLM graph builder...")
    builder = LLMGraphBuilder(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
    )

    # Process chunks
    print("\n" + "="*80)
    print("PROCESSING CHUNKS")
    print("="*80)

    stats = builder.build_graph_from_chunks(
        chunks,
        extract_courses=True,
        extract_programs=True,
        extract_policies=True
    )

    # Summary
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    print(f"\nResults from {len(chunks)} chunks:")
    print(f"  - Courses: {stats['courses']}")
    print(f"  - Programs: {stats['programs']}")
    print(f"  - Policies: {stats['policies']}")

    if stats['courses'] > 0 or stats['programs'] > 0 or stats['policies'] > 0:
        print("\n[SUCCESS] LLM extraction is working!")
        print("\nTo rebuild the full graph, run:")
        print("  python scripts/rebuild_graph_with_llm.py")
    else:
        print("\n[WARNING] No entities extracted. These chunks may not contain course/program info.")
        print("This is normal if the sample chunks are from policy sections.")

    builder.close()


if __name__ == "__main__":
    main()
