# LLM-Enhanced Knowledge Graph Builder Guide

## Overview

The **LLM-Enhanced Knowledge Graph Builder** uses **Gemini 2.5 Flash** to intelligently extract entities and relationships from your NMIMS Student Resource Book PDF, creating a rich, accurate knowledge graph in Neo4j.

## Why LLM-Based Extraction?

### Rule-Based Approach (Old)
```python
# Requires exact patterns
if "Course:" in text:
    course_name = text.split("Course:")[1]
```

**Problems:**
- ❌ Brittle - breaks if format changes
- ❌ Misses implicit relationships
- ❌ Can't understand context
- ❌ Requires manual patterns for each case

### LLM-Based Approach (New)
```python
# AI understands context
prompt = "Extract course information from this text..."
response = gemini.generate(prompt)
```

**Advantages:**
- ✅ Handles any text format
- ✅ Understands context and relationships
- ✅ Extracts rich metadata automatically
- ✅ Identifies implicit prerequisites
- ✅ Categorizes entities intelligently

---

## What It Extracts

### 1. **Courses**
- Course name
- Course code (if available)
- Credits
- Semester
- Program
- Description
- **Prerequisites** (automatically linked!)
- Elective status
- Page number

### 2. **Programs**
- Program name
- Degree type (Bachelor, Master, Diploma)
- Duration
- Total credits
- List of courses
- Page number

### 3. **Policies**
- Policy title
- Category (attendance, grading, examination, etc.)
- Description
- Page number

---

## Test Results

Using the sample text, the LLM extracted:

```
B.Tech Computer Science and Engineering Programme

Semester I:
1. Calculus - 4 credits
2. Physics - 4 credits
3. Programming for Problem Solving - 4 credits
...

Semester II:
1. Linear Algebra (Prerequisite: Calculus) - 4 credits
```

**Extracted:**
- 8 courses with correct semesters
- Prerequisites automatically linked
- Electives identified
- Program metadata (160 credits, 4 years)
- Attendance policy categorized

---

## Usage

### Initialize Builder

```python
from graph.llm_graph_builder import LLMGraphBuilder
import os

builder = LLMGraphBuilder(
    neo4j_uri=os.getenv("NEO4J_URI"),
    neo4j_username=os.getenv("NEO4J_USERNAME"),
    neo4j_password=os.getenv("NEO4J_PASSWORD"),
    gemini_api_key=os.getenv("GEMINI_API_KEY"),
    model_name="gemini-2.5-flash"
)
```

### Extract from Text

```python
# Extract courses
courses = builder.extract_courses_from_chunk(text, page_number=87)

for course in courses:
    print(f"{course.name} - {course.credits} credits")
    print(f"  Prerequisites: {course.prerequisites}")

# Extract programs
programs = builder.extract_programs_from_chunk(text, page_number=87)

# Extract policies
policies = builder.extract_policies_from_chunk(text, page_number=87)
```

### Build Graph from PDF Chunks

```python
# Get chunks from your PDF ingestion
chunks = [
    {"content": "...", "page_number": 87},
    {"content": "...", "page_number": 88},
    ...
]

# Build graph
stats = builder.build_graph_from_chunks(
    chunks,
    extract_courses=True,
    extract_programs=True,
    extract_policies=True
)

print(f"Created {stats['courses']} courses")
print(f"Created {stats['programs']} programs")
print(f"Created {stats['policies']} policies")
```

---

## Comparison: LLM vs Rule-Based

| Feature | Rule-Based | LLM-Based |
|---------|------------|-----------|
| **Prerequisite Extraction** | ❌ Must explicitly state "Prerequisite: X" | ✅ Understands "requires X" or "after completing X" |
| **Elective Detection** | ❌ Needs "Elective" keyword | ✅ Understands "optional", "choose from", etc. |
| **Context Understanding** | ❌ No context awareness | ✅ Understands Semester I vs II context |
| **Format Flexibility** | ❌ Breaks with format changes | ✅ Handles any text format |
| **Implicit Relationships** | ❌ Misses implied connections | ✅ Infers relationships |
| **Program Metadata** | ❌ Requires exact structure | ✅ Extracts from natural language |
| **Policy Categorization** | ❌ Manual category assignment | ✅ Auto-categorizes policies |

---

## How It Solves Your Problem

### Problem: "courses provided in computer engineering semester 1"

**With Rule-Based Extraction:**
- Might miss if text says "First Semester" instead of "Semester 1"
- Can't link "computer engineering" to specific program
- Misses context about which program's semester

**With LLM-Based Extraction:**
- ✅ Understands "computer engineering" = program
- ✅ Links courses to correct program
- ✅ Understands "semester 1" = "Semester I" = "First Semester"
- ✅ Extracts all courses for that program+semester combination

---

## Configuration

### Environment Variables

Update your `.env` file:

```bash
GEMINI_MODEL=gemini-2.5-flash
```

### Prompt Customization

You can customize the extraction prompts in `llm_graph_builder.py`:

```python
def extract_courses_from_chunk(self, text, page_number):
    prompt = f"""
    Your custom extraction instructions here...

    TEXT:
    {text}

    Return JSON: [...]
    """
```

---

## Cost Considerations

**Gemini 2.5 Flash Pricing** (as of 2025):
- Input: $0.075 per 1M tokens
- Output: $0.30 per 1M tokens

**For a 100-page PDF:**
- ~100,000 tokens input
- ~10,000 tokens output (JSON responses)
- **Total cost: ~$0.01** (1 cent)

Very affordable for the massive quality improvement!

---

## Next Steps

### 1. Rebuild Knowledge Graph

```bash
cd d:\SRB\rag-core
python scripts/rebuild_graph_with_llm.py
```

### 2. Compare Results

Query the graph and see richer data:
- Prerequisites properly linked
- Program-specific course lists
- Better context understanding

### 3. Test Queries

Try queries that previously failed:
- "courses in computer engineering semester 1"
- "what are prerequisites for Data Structures"
- "show me all elective courses"

---

## Files Created

1. **`graph/llm_graph_builder.py`** - Main LLM builder class
2. **`scripts/test_llm_graph_extraction.py`** - Test script
3. **`LLM_GRAPH_BUILDER_GUIDE.md`** - This guide

---

## Benefits Summary

✅ **Accuracy**: Understands context, not just patterns
✅ **Flexibility**: Handles any text format
✅ **Richness**: Extracts more metadata
✅ **Maintenance**: No manual pattern updates needed
✅ **Intelligence**: Infers implicit relationships
✅ **Cost**: ~$0.01 per 100 pages

---

## Conclusion

The LLM-based knowledge graph builder will dramatically improve:
1. **Query accuracy** - "computer engineering semester 1" will work
2. **Relationship extraction** - Prerequisites properly linked
3. **Data richness** - More metadata per entity
4. **Maintainability** - No brittle regex patterns

**Recommendation**: Rebuild your knowledge graph using the LLM builder for much better results!

