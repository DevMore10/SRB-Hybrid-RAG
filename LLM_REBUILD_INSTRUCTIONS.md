# LLM Knowledge Graph Rebuild - Instructions

## Summary

You now have an **LLM-powered knowledge graph builder** that uses **Gemini 2.5 Pro** to intelligently extract entities from your NMIMS PDF. This will dramatically improve query accuracy.

---

## Test Results

✅ **Tested successfully** with 5 sample chunks:
- 1 Program extracted
- 4 Policies extracted
- Total processing time: ~2 minutes for 5 chunks

---

## How to Rebuild the Full Graph

### Step 1: Run the Rebuild Script

```bash
cd d:\SRB\rag-core
python scripts/rebuild_graph_with_llm.py
```

### Step 2: Confirm Deletion

The script will ask:
```
Clear existing LLM-extracted nodes? (yes/no):
```

Type `yes` to rebuild from scratch.

### Step 3: Wait for Completion

- **Chunks to process**: 738 (636 text + 102 tables)
- **Time estimate**: 30-45 minutes
- **Cost estimate**: ~$0.50 (very affordable)

Progress will be shown in real-time.

---

## What Gets Extracted

### Courses
- Name, code, credits
- Semester, program
- **Prerequisites linked automatically**
- Elective status
- Page numbers

### Programs
- Name, degree type
- Duration, total credits
- Course lists

### Policies
- Title, category
- Descriptions
- Auto-categorized (attendance, grading, etc.)

---

## After Rebuild

### 1. Restart Backend

```bash
cd d:\SRB\rag-core\api
python -m uvicorn app:app --reload
```

### 2. Test These Queries

Try queries that previously failed:

```
"courses provided in computer engineering semester 1"
"what are prerequisites for Data Structures"
"show me elective courses in B.Tech"
"which courses are offered in Semester I"
```

---

## Why This Helps

**Problem**: Query "courses in computer engineering semester 1" returned:
> "I don't have information..."

**Root Cause**: Rule-based extraction couldn't understand:
- Program-course relationships
- Semester context
- Implicit connections

**Solution**: LLM understands:
- ✅ "computer engineering" = program name
- ✅ "semester 1" = course placement
- ✅ Context and relationships
- ✅ Prerequisites from natural language

---

## Configuration

Current settings in `.env`:
```
GEMINI_MODEL=gemini-2.5-pro
```

To test with limited chunks first:
```bash
# Add to .env
REBUILD_LIMIT=50

# Run rebuild
python scripts/rebuild_graph_with_llm.py
```

---

## Cost Breakdown

**Gemini 2.5 Pro Pricing**:
- Input: $1.25 per 1M tokens
- Output: $5.00 per 1M tokens

**For Full PDF (738 chunks)**:
- Input tokens: ~300,000 (~$0.375)
- Output tokens: ~30,000 (~$0.150)
- **Total**: ~$0.50

---

## Files Created

1. **`graph/llm_graph_builder.py`**
   - LLM-based extraction engine
   - Uses Gemini 2.5 Pro

2. **`scripts/rebuild_graph_with_llm.py`**
   - Full rebuild script
   - Processes all chunks

3. **`scripts/test_llm_rebuild.py`**
   - Test with 5 chunks
   - Quick verification

4. **`LLM_GRAPH_BUILDER_GUIDE.md`**
   - Detailed technical guide
   - API documentation

5. **`LLM_REBUILD_INSTRUCTIONS.md`**
   - This file
   - Quick reference

---

## Ready to Rebuild?

```bash
cd d:\SRB\rag-core
python scripts/rebuild_graph_with_llm.py
```

The script will guide you through the process!
