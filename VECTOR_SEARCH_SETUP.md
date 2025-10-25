# Vector Search Setup Guide

This guide explains how to set up and run the vector search system for the NMIMS SRB Knowledge Graph RAG.

## Prerequisites

### 1. API Keys Required

Ensure your `.env` file contains:

```bash
# Voyage AI (Embeddings) - Required
VOYAGE_API_KEY=pa-xxxxx

# Qdrant Cloud (Vector Database) - Required
QDRANT_URL=https://xxxxx.gcp.cloud.qdrant.io:6333
QDRANT_API_KEY=xxxxx

# Already configured from Phase 1
NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=xxxxx
```

### 2. Qdrant Cloud Setup

If the current Qdrant API key has restricted permissions (403 Forbidden), you need to:

**Option A: Update Qdrant API Key Permissions**
1. Go to [Qdrant Cloud Console](https://cloud.qdrant.io/)
2. Select your cluster
3. Go to "API Keys" section
4. Create a new API key with **full access** (read + write)
5. Update `QDRANT_API_KEY` in `.env`

**Option B: Use Local Qdrant (for development)**
1. Install Docker
2. Run: `docker run -p 6333:6333 qdrant/qdrant`
3. Update `.env`: `QDRANT_URL=http://localhost:6333`
4. Remove or comment out `QDRANT_API_KEY`

---

## Setup Steps

### Step 1: Initialize Qdrant Collections

Create the two required collections:
- `srb_course_tables` - For course structure tables
- `srb_text_chunks` - For policy and guideline text

```bash
cd d:/SRB/rag-core

# First time setup
python scripts/setup_qdrant.py

# Or recreate existing collections
python scripts/setup_qdrant.py --recreate
```

**Expected Output:**
```
✓ Connected to Qdrant
✓ Collections created successfully

srb_course_tables:
  ✓ Status: green
  ✓ Points: 0

srb_text_chunks:
  ✓ Status: green
  ✓ Points: 0
```

---

### Step 2: Run Sample Ingestion (Recommended First)

Test the pipeline with just 10 pages to verify everything works:

```bash
python scripts/ingest_srb.py --sample
```

**What happens:**
1. Parses first 10 pages from SRB.json
2. Creates ~10-15 table chunks and ~50 text chunks
3. Embeds chunks with Voyage AI (~30 seconds)
4. Stores in Qdrant collections

**Expected Output:**
```
STEP 1: PARSING SRB.json
✓ Parsed 10 pages

STEP 2: CHUNKING CONTENT
✓ Created 12 table chunks
✓ Created 48 text chunks

STEP 3: EMBEDDING CHUNKS
Embedding chunks: 100%|████████| 1/1 [00:30<00:00]
✓ Embedded 12 table chunks
✓ Embedded 48 text chunks

STEP 4: STORING IN QDRANT
✓ Upserted 12 table chunks
✓ Upserted 48 text chunks

✅ INGESTION COMPLETE!
```

**Time estimate:** ~2 minutes

---

### Step 3: Run Full Ingestion

Once sample ingestion works, ingest the full document:

```bash
python scripts/ingest_srb.py
```

**What happens:**
1. Parses all 121 pages from SRB.json
2. Creates ~112 table chunks and ~450 text chunks
3. Embeds ~600 chunks with Voyage AI
4. Stores in Qdrant collections

**Time estimate:** ~10-15 minutes
- Parsing: 1 minute
- Chunking: 1 minute
- Embedding: 8-10 minutes (rate-limited)
- Storage: 1 minute

**Expected Output:**
```
Summary:
  Pages processed: 121
  Table chunks: 112
  Text chunks: 487
  Total vectors: 599
  Collections: 2

🎉 Vector database ready for queries!
```

---

### Step 4: Test Vector Search

Verify the system with sample queries:

```bash
python scripts/test_vector_search.py
```

**What happens:**
- Tests 3 different query types
- Searches both collections
- Shows top results with scores

**Example Queries:**
1. "What courses are in B.Tech IT Semester 1?" → Searches tables
2. "What is the attendance policy?" → Searches text
3. "How many credits are required?" → Searches tables

**Expected Output:**
```
Query 1: Course structure query
✓ Query embedded (dim: 1024)
✓ Found 3 results

Result 1 (score: 0.8523):
  Chunk ID: table_p76_0
  Page: 76
  Content: Course Structure for B Tech Information Technology...
  Program: B Tech Information Technology
  Semester: Semester I
  Courses: 9 courses

✅ VECTOR SEARCH TEST COMPLETE!
```

---

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    SRB.json (4MB, 121 pages)                │
└───────────────────────────┬─────────────────────────────────┘
                            │
                ┌───────────▼──────────┐
                │  LlamaIndex Parser   │
                │  ✓ 112 tables        │
                │  ✓ 1,310 text blocks │
                └───────────┬──────────┘
                            │
                ┌───────────▼──────────┐
                │   Smart Chunker      │
                │  ✓ 112 table chunks  │
                │  ✓ ~450 text chunks  │
                └───────────┬──────────┘
                            │
                ┌───────────▼──────────┐
                │  Voyage Embedder     │
                │  ✓ voyage-3-large    │
                │  ✓ 1024 dimensions   │
                │  ✓ Batch processing  │
                └───────────┬──────────┘
                            │
                ┌───────────▼──────────┐
                │   Qdrant Storage     │
                │  ✓ srb_course_tables │
                │  ✓ srb_text_chunks   │
                └──────────────────────┘
```

---

## Troubleshooting

### Issue: "403 Forbidden" when creating collections

**Cause:** Qdrant API key has read-only permissions

**Solution:**
1. Go to Qdrant Cloud Console
2. Create new API key with write permissions
3. Update `.env` with new key
4. Re-run setup script

### Issue: "VOYAGE_API_KEY not found"

**Cause:** Missing Voyage AI API key

**Solution:**
1. Sign up at [Voyage AI](https://www.voyageai.com/)
2. Get API key from dashboard
3. Add to `.env`: `VOYAGE_API_KEY=pa-xxxxx`

### Issue: Embedding takes too long

**Cause:** Rate limiting (300 RPM on free tier)

**Solutions:**
1. Use `--sample` flag for testing
2. Upgrade to paid Voyage AI plan
3. Be patient - full ingestion takes ~10 minutes

### Issue: "Collection not found" during search

**Cause:** Collections not created or ingestion not run

**Solution:**
1. Run: `python scripts/setup_qdrant.py`
2. Run: `python scripts/ingest_srb.py --sample`
3. Verify collections exist

---

## Collection Schemas

### srb_course_tables
```python
{
  'content': str,           # Table markdown
  'chunk_type': 'table',
  'page_number': int,
  'program': str,           # "B Tech Information Technology"
  'program_type': str,      # "B Tech"
  'semester': str,          # "Semester I"
  'batch': str,             # "2024-28"
  'year': str,              # "First Year"
  'academic_year': str,     # "2024-25"
  'total_credits': int,
  'course_count': int,
  'has_electives': bool,
  'courses': [              # List of course dictionaries
    {'name': str, 'credits': int}
  ]
}
```

### srb_text_chunks
```python
{
  'content': str,           # Text content
  'chunk_type': str,        # "policy" | "guideline" | "procedure" | "general"
  'page_number': int,
  'section': str,           # "Attendance Rules"
  'has_table_reference': bool
}
```

---

## Next Steps

After vector search is working:

1. **Implement Hybrid Retrieval**
   - Combine vector search (Qdrant) with graph traversal (Neo4j)
   - Route queries to appropriate retrieval strategy

2. **Add Reranking**
   - Integrate Jina Reranker v2
   - Improve result relevance

3. **Build LangGraph Workflow**
   - Orchestrate query → retrieve → rerank → generate
   - Support streaming responses

4. **Add Query Router**
   - Classify query types
   - Determine optimal retrieval strategy

5. **Integrate Gemini LLM**
   - Generate final answers
   - Add citation formatting

---

## Performance Expectations

### Ingestion (Full Document)
- **Time:** 10-15 minutes
- **API Calls:** ~5-6 Voyage API requests (128 texts per batch)
- **Storage:** ~600 vectors × 1024 dimensions
- **Cost:** Free tier sufficient for development

### Search (Per Query)
- **Time:** <1 second
- **API Calls:** 1 Voyage API call (query embedding)
- **Results:** Top 5-10 most relevant chunks
- **Cost:** Minimal (one embedding per query)

---

## Resources

- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Voyage AI Documentation](https://docs.voyageai.com/)
- [LlamaIndex Documentation](https://docs.llamaindex.ai/)

---

**Last Updated:** 2025-10-25
**Phase:** Vector Search Integration Complete
**Status:** Ready for Hybrid Retrieval Implementation
