"""
Test Voyage Embedder.

Note: This test requires a valid Voyage AI API key.
Set VOYAGE_API_KEY in .env file.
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


def main():
    """Test embedder with small sample"""
    logger.info("=" * 80)
    logger.info("TESTING VOYAGE EMBEDDER")
    logger.info("=" * 80)

    # Load environment
    load_dotenv()
    api_key = os.getenv("VOYAGE_API_KEY")

    if not api_key:
        logger.error("VOYAGE_API_KEY not found in environment")
        logger.error("Please set it in .env file or export it")
        return 1

    logger.info("✓ Voyage API key found")

    # Step 1: Parse and chunk a small sample (first 5 pages)
    logger.info("\nStep 1: Parsing and chunking sample pages...")
    json_path = "d:/SRB/data/processed/SRB.json"

    parser = LlamaIndexParser(json_path)
    all_pages = parser.parse()

    # Take only first 5 pages for testing
    sample_pages = all_pages[:5]
    logger.info(f"Using {len(sample_pages)} pages for testing")

    chunker = SmartChunker(text_chunk_size=800, text_chunk_overlap=150)
    table_chunks, text_chunks = chunker.chunk_document(sample_pages)

    logger.info(f"✓ Created {len(table_chunks)} table chunks")
    logger.info(f"✓ Created {len(text_chunks)} text chunks")

    # Step 2: Initialize embedder
    logger.info("\nStep 2: Initializing Voyage Embedder...")
    embedder = VoyageEmbedder(
        api_key=api_key,
        model="voyage-3-large",
        batch_size=128,
        cache_dir="d:/SRB/data/cache"
    )

    stats = embedder.get_stats()
    logger.info(f"✓ Model: {stats['model']}")
    logger.info(f"✓ Batch size: {stats['batch_size']}")
    logger.info(f"✓ Cache enabled: {stats['cache_enabled']}")

    # Step 3: Embed chunks (limited sample)
    logger.info("\nStep 3: Embedding chunks...")
    logger.info("This may take 30-60 seconds depending on API rate limits...")

    # Limit to first 10 chunks of each type for faster testing
    sample_tables = table_chunks[:10]
    sample_texts = text_chunks[:20]

    logger.info(f"Embedding {len(sample_tables)} table chunks and {len(sample_texts)} text chunks...")

    try:
        embedded_tables, embedded_texts = embedder.embed_chunks(
            sample_tables,
            sample_texts,
            show_progress=True
        )

        logger.info(f"✓ Embedded {len(embedded_tables)} table chunks")
        logger.info(f"✓ Embedded {len(embedded_texts)} text chunks")

        # Step 4: Verify embeddings
        logger.info("\n" + "=" * 80)
        logger.info("EMBEDDING VERIFICATION")
        logger.info("=" * 80)

        if embedded_tables:
            sample = embedded_tables[0]
            logger.info(f"\nSample table embedding:")
            logger.info(f"  Chunk ID: {sample.chunk_id}")
            logger.info(f"  Chunk type: {sample.chunk_type}")
            logger.info(f"  Content length: {len(sample.content)} chars")
            logger.info(f"  Embedding dimension: {len(sample.embedding)}")
            logger.info(f"  Embedding sample (first 5): {sample.embedding[:5]}")
            logger.info(f"  Metadata keys: {list(sample.metadata.keys())}")

        if embedded_texts:
            sample = embedded_texts[0]
            logger.info(f"\nSample text embedding:")
            logger.info(f"  Chunk ID: {sample.chunk_id}")
            logger.info(f"  Chunk type: {sample.chunk_type}")
            logger.info(f"  Content preview: {sample.content[:100]}...")
            logger.info(f"  Embedding dimension: {len(sample.embedding)}")
            logger.info(f"  Embedding sample (first 5): {sample.embedding[:5]}")
            logger.info(f"  Text classification: {sample.metadata.get('chunk_type')}")

        # Step 5: Validation
        logger.info("\n" + "=" * 80)
        logger.info("VALIDATION")
        logger.info("=" * 80)

        checks = [
            (len(embedded_tables) == len(sample_tables), f"✓ All table chunks embedded" if len(embedded_tables) == len(sample_tables) else f"✗ Expected {len(sample_tables)}, got {len(embedded_tables)}"),
            (len(embedded_texts) == len(sample_texts), f"✓ All text chunks embedded" if len(embedded_texts) == len(sample_texts) else f"✗ Expected {len(sample_texts)}, got {len(embedded_texts)}"),
            (len(embedded_tables[0].embedding) == 1024 if embedded_tables else False, "✓ Embedding dimension correct (1024)" if embedded_tables and len(embedded_tables[0].embedding) == 1024 else "✗ Wrong embedding dimension"),
            (all(isinstance(e.embedding, list) for e in embedded_tables + embedded_texts), "✓ All embeddings are lists" if all(isinstance(e.embedding, list) for e in embedded_tables + embedded_texts) else "✗ Some embeddings are not lists"),
            (all(all(isinstance(x, float) for x in e.embedding) for e in embedded_tables + embedded_texts), "✓ All embedding values are floats" if all(all(isinstance(x, float) for x in e.embedding) for e in embedded_tables + embedded_texts) else "✗ Some embedding values are not floats"),
        ]

        all_passed = True
        for passed, message in checks:
            logger.info(f"  {message}")
            if not passed:
                all_passed = False

        # Save cache
        embedder.save_cache()
        logger.info(f"\n✓ Cache saved ({stats['cache_size']} embeddings)")

        if all_passed:
            logger.info("\n" + "=" * 80)
            logger.info("✅ ALL TESTS PASSED!")
            logger.info("=" * 80)
            logger.info("\nVoyage Embedder is working correctly.")
            logger.info("Ready to embed full document (~600 chunks).")
            return 0
        else:
            logger.error("\n" + "=" * 80)
            logger.error("❌ SOME TESTS FAILED")
            logger.error("=" * 80)
            return 1

    except Exception as e:
        logger.error(f"\n❌ Error during embedding: {e}")
        logger.error("Check your API key and internet connection")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
