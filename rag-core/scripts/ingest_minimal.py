"""
Minimal SRB ingestion - just first 5 pages for testing.
This proves the pipeline works without overloading your PC.
"""

import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from dotenv import load_dotenv

from ingestion.llamaindex_parser import LlamaIndexParser
from ingestion.chunker import SmartChunker
from ingestion.embedder import VoyageEmbedder
from storage.qdrant_client import QdrantManager


def main():
    """Run minimal ingestion - first 5 pages only"""

    print("="*60)
    print("MINIMAL SRB INGESTION - First 5 pages only")
    print("="*60)

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")

    print("\n[1/5] Parsing SRB.json...")
    json_path = "d:/SRB/data/processed/SRB.json"
    parser_obj = LlamaIndexParser(json_path)
    all_pages = parser_obj.parse()

    # ONLY FIRST 5 PAGES
    pages = all_pages[:5]
    print(f"  -> Processing {len(pages)} pages (out of {len(all_pages)} total)")

    print("\n[2/5] Chunking content...")
    chunker = SmartChunker(text_chunk_size=800, text_chunk_overlap=150)
    table_chunks, text_chunks = chunker.chunk_document(pages)
    print(f"  -> {len(table_chunks)} table chunks")
    print(f"  -> {len(text_chunks)} text chunks")
    print(f"  -> {len(table_chunks) + len(text_chunks)} total chunks")

    print("\n[3/5] Embedding chunks...")
    embedder = VoyageEmbedder(
        api_key=voyage_key,
        model="voyage-3-large",
        batch_size=32,  # Small batch size
        cache_dir="d:/SRB/data/cache"
    )

    embedded_tables, embedded_texts = embedder.embed_chunks(
        table_chunks,
        text_chunks,
        show_progress=True
    )
    embedder.save_cache()
    print(f"  -> Embedded {len(embedded_tables)} tables")
    print(f"  -> Embedded {len(embedded_texts)} texts")

    print("\n[4/5] Storing in Qdrant...")
    qdrant = QdrantManager(
        url=qdrant_url,
        api_key=qdrant_key,
        vector_size=1024
    )

    # Create collections
    qdrant.create_collections(recreate=False)

    # Store data
    if embedded_tables:
        qdrant.upsert_table_chunks(embedded_tables, batch_size=50)
        print(f"  -> Stored {len(embedded_tables)} table chunks")

    if embedded_texts:
        qdrant.upsert_text_chunks(embedded_texts, batch_size=50)
        print(f"  -> Stored {len(embedded_texts)} text chunks")

    print("\n[5/5] Verification...")
    stats = qdrant.get_collection_stats()
    for collection_name, info in stats.items():
        print(f"\n  {collection_name}:")
        print(f"    Points: {info.get('points_count', 0)}")
        print(f"    Status: {info.get('status', 'unknown')}")

    print("\n" + "="*60)
    print("[SUCCESS] Minimal ingestion complete!")
    print("="*60)
    print(f"\nProcessed: {len(pages)} pages")
    print(f"Stored: {len(embedded_tables) + len(embedded_texts)} vectors")
    print("\nNext step: Scale up to full 121 pages once verified working")

    return 0


if __name__ == "__main__":
    sys.exit(main())
