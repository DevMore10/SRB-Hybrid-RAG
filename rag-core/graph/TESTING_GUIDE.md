# 🧪 Knowledge Graph Builder Testing Guide

This guide helps you safely test different graph building approaches without breaking your existing setup.

## 🎯 Overview

You now have **4 graph builder options**:

| Builder        | Mode Flag           | Description                                    | Best For               |
| -------------- | ------------------- | ---------------------------------------------- | ---------------------- |
| **Standard**   | (default)           | Original parser, first semesters only          | Fast, predictable      |
| **Enhanced**   | `--enhanced`        | Captures ALL semesters including continuations | Complete data          |
| **LangChain**  | `--mode langchain`  | 🆕 Gemini 2.5 Pro + implicit relationships     | Semantic understanding |
| **LlamaIndex** | `--mode llamaindex` | 🚧 Coming soon                                 | Auto entity extraction |

---

## 🚀 Quick Start - Testing LangChain Builder

### 1️⃣ Install New Dependencies

```bash
cd rag-core
pip install -r requirements.txt
```

This adds:

- `langchain-experimental` (for LLMGraphTransformer)
- `langchain-community` (for Neo4jGraph)

### 2️⃣ Backup Current Graph (Optional)

Your current graph can be restored anytime:

```bash
# Export current graph
python scripts/build_graph.py --no-prompt
# (Graph is exported to data/processed/graph_export.cypher)
```

### 3️⃣ Test LangChain Builder

```bash
# Clear and rebuild with LangChain
python scripts/build_graph.py --clear --mode langchain
```

**Expected output:**

```
🤖 Building graph using LangChain + Gemini 2.5 Pro...
   This uses LLM to extract implicit relationships

🔄 Normalizing entity names...
✓ Entity names normalized

📄 Converting tables to documents...
✓ Created 45 documents from tables

🤖 Processing with Gemini 2.5 Pro (9 batches)...
   (This may take a few minutes)

   Batch 1/9: Processing 5 documents...
      ✓ Extracted 5 graph documents
   ...

✓ Found 127 LLM-discovered relationships
💾 Writing to Neo4j...
✅ LangChain graph building complete!

📈 Summary:
  • Courses created: 234
  • Programs created: 12
  • Semesters created: 48
  • Departments created: 8
```

### 4️⃣ Compare Results

```bash
python scripts/compare_builders.py
```

This shows node/relationship counts and samples.

---

## 📊 Comparison Strategy

### Test Each Builder

```bash
# 1. Standard (baseline)
python scripts/build_graph.py --clear
python scripts/compare_builders.py > results_standard.txt

# 2. Enhanced
python scripts/build_graph.py --clear --enhanced
python scripts/compare_builders.py > results_enhanced.txt

# 3. LangChain (new)
python scripts/build_graph.py --clear --mode langchain
python scripts/compare_builders.py > results_langchain.txt
```

### Key Metrics to Compare

- **Node count**: More nodes = more granular
- **Relationship count**: More relationships = better connectivity
- **Relationship types**: Check for implicit relationships like `PREREQUISITE`, `COVERS_TOPIC`
- **Query performance**: Test actual queries in Neo4j Browser

---

## 🔍 What LangChain Builder Does Differently

### 1. Entity Normalization

Automatically converts abbreviations:

- `ML` → `Machine Learning`
- `AI` → `Artificial Intelligence`
- `DBMS` → `Database Management Systems`

**Result**: Fewer duplicate nodes, cleaner graph

### 2. Implicit Relationship Extraction

Uses Gemini 2.5 Pro to find:

- Prerequisites (Course A requires Course B)
- Co-requisites (Course A pairs with Course B)
- Topic coverage (Course covers Machine Learning)
- Skills required

**Result**: Richer semantic connections

### 3. Structured + Semantic Parsing

Combines:

- Your existing JSON structure (programs, semesters, courses)
- LLM understanding (relationships, topics, skills)

**Result**: Best of both worlds

---

## 🎛️ Configuration

Models are now centralized in `utils/model_config.py`:

```python
from utils.model_config import ModelConfig

# Check what models are being used
print(ModelConfig.get_graph_building_model())  # gemini-2.5-pro
print(ModelConfig.get_rag_generation_model())  # gemini-2.0-flash-exp-1206
```

To change models, edit `utils/model_config.py` instead of hunting through code.

---

## 🐛 Troubleshooting

### "Import langchain_experimental not found"

```bash
pip install langchain-experimental>=0.3.0
```

### "Rate limit exceeded"

Gemini 2.5 Pro has rate limits. If you hit them:

1. Reduce batch size in `builder_langchain.py` (line 231):

   ```python
   batch_size = 3  # Lower = slower but safer
   ```

2. Or wait a minute and retry

### Graph looks wrong

Revert to your original builder:

```bash
python scripts/build_graph.py --clear  # Uses standard builder
```

---

## 📈 Next Steps

### If LangChain Works Well ✅

1. Make it default:

   ```python
   # In config.py
   default_builder = "langchain"
   ```

2. Move on to LlamaIndex testing

### If Standard is Better ✅

No problem! You haven't broken anything:

```bash
python scripts/build_graph.py --clear  # Back to standard
```

### Want Both? ✅

Keep both builders, choose per use case:

- **LangChain**: For complex queries needing semantic understanding
- **Standard/Enhanced**: For fast rebuilds and predictable results

---

## 💰 Cost Considerations

**LangChain Builder**:

- Uses Gemini 2.5 Pro (experimental, free tier available)
- ~5-10 API calls per table
- Estimated cost: $0.01-0.10 per full rebuild (depending on SRB size)

**Standard/Enhanced**:

- No LLM calls
- Free

**Recommendation**: Test with LangChain, use standard for dev iterations.

---

## 🔄 Rollback Instructions

If anything goes wrong:

```bash
# 1. Clear graph
python scripts/build_graph.py --clear

# 2. Rebuild with standard builder
python scripts/build_graph.py

# 3. Or restore from Cypher export
# (Use Neo4j Browser to import data/processed/graph_export.cypher)
```

---

## 📝 Questions?

Run the comparison script to see current state:

```bash
python scripts/compare_builders.py
```

Check model configuration:

```bash
python utils/model_config.py
```

---

## ✅ Testing Checklist

- [ ] Install new dependencies
- [ ] Run LangChain builder with `--mode langchain`
- [ ] Compare results with `compare_builders.py`
- [ ] Test queries in Neo4j Browser
- [ ] Check relationship types (should include PREREQUISITE, etc.)
- [ ] Verify entity normalization (no more "ML" vs "Machine Learning")
- [ ] Measure build time
- [ ] Decide: keep LangChain or revert to standard?

---

**Ready to test!** 🚀

Start with:

```bash
pip install -r requirements.txt
python scripts/build_graph.py --clear --mode langchain
```
