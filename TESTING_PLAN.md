# 🧪 Complete Builder Testing Plan

## 📋 Available Builders

You now have **5 graph builder options**:

| #   | Builder        | Command             | Description                    | Speed       | Cost        |
| --- | -------------- | ------------------- | ------------------------------ | ----------- | ----------- |
| 1   | **Standard**   | `--mode standard`   | Original, first semesters only | ⚡⚡⚡ Fast | Free        |
| 2   | **Enhanced**   | `--mode enhanced`   | All semesters, proven          | ⚡⚡ Fast   | Free        |
| 3   | **LangChain**  | `--mode langchain`  | LLM semantic relationships     | ⚡ Slow     | ~$0.01-0.05 |
| 4   | **LlamaIndex** | `--mode llamaindex` | Fully automatic extraction     | ⚡ Slowest  | ~$0.05-0.15 |
| 5   | **Hybrid**     | `--mode hybrid`     | Best of Enhanced + LangChain   | ⚡ Medium   | ~$0.01-0.05 |

---

## 🎯 Testing Sequence (As You Requested)

### Current Status

✅ **LangChain tested**: 149 nodes, 351 relationships

### Remaining Tests

#### 1️⃣ LlamaIndex Builder

```bash
# Install dependencies
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini

# Test
python scripts/build_graph.py --clear --mode llamaindex

# Save results
python scripts/save_current_stats.py > results_llamaindex.txt
```

**Expected:**

- Fully automatic entity/relationship extraction
- May find different entity types (LlamaIndex decides)
- Slower but potentially discovers more semantic connections

---

#### 2️⃣ Hybrid Builder

```bash
# Test
python scripts/build_graph.py --clear --mode hybrid

# Save results
python scripts/save_current_stats.py > results_hybrid.txt
```

**Expected:**

- All courses/programs from Enhanced builder (~1000+ nodes)
- PLUS semantic relationships from LangChain
- Best data coverage + semantic understanding

---

#### 3️⃣ Enhanced Builder (Restore Original)

```bash
# Restore your original working graph
python scripts/build_graph.py --clear --enhanced

# Save results
python scripts/save_current_stats.py > results_enhanced.txt
```

**Expected:**

- 1,053 nodes, 2,251 relationships (your original)
- Proven, reliable, production-ready

---

## 📊 Comparison Matrix

After all tests, compare:

| Metric            | LangChain | LlamaIndex | Hybrid | Enhanced |
| ----------------- | --------- | ---------- | ------ | -------- |
| **Nodes**         | 149       | ?          | ?      | 1,053    |
| **Relationships** | 351       | ?          | ?      | 2,251    |
| **Courses**       | 128       | ?          | ?      | 1,032    |
| **Programs**      | 13        | ?          | ?      | 14       |
| **Build Time**    | ~6 min    | ?          | ?      | ~3 min   |
| **Semantic Rels** | ✅        | ✅         | ✅     | ❌       |
| **Coverage**      | Partial   | ?          | Full   | Full     |

---

## 🎯 Decision Guide

### Choose **LlamaIndex** if:

- You want fully automatic extraction
- You don't want to maintain parsing logic
- You're okay with slower builds
- You want LlamaIndex's semantic understanding

### Choose **Hybrid** if:

- You want complete data coverage (all courses)
- You want semantic relationships (prerequisites, topics)
- You want best of both worlds
- **Recommended for production**

### Choose **Enhanced** if:

- You need fast, predictable builds
- You don't need semantic relationships
- Your current system works fine
- **Recommended for development/testing**

### Choose **LangChain** if:

- You have small datasets
- You want fine control over relationships
- You prefer LangChain's ecosystem

---

## 🚀 Quick Test All (15 minutes)

```bash
# Save each result as you go

# 1. LlamaIndex
python scripts/build_graph.py --clear --mode llamaindex
python scripts/save_current_stats.py > results_llamaindex.txt

# 2. Hybrid
python scripts/build_graph.py --clear --mode hybrid
python scripts/save_current_stats.py > results_hybrid.txt

# 3. Enhanced (restore original)
python scripts/build_graph.py --clear --enhanced
python scripts/save_current_stats.py > results_enhanced.txt

# Compare all results
cat results_*.txt
```

---

## 💡 Recommendation

Based on preliminary results:

**For Production**: Use **Hybrid** builder

- Combines Enhanced's complete coverage (1000+ nodes)
- - LangChain's semantic relationships
- Best query capabilities

**For Development**: Use **Enhanced** builder

- Fast iterations
- Predictable results
- Zero API costs

---

## 📝 Next Steps

1. ✅ Test LlamaIndex builder
2. ✅ Test Hybrid builder
3. ✅ Test Enhanced builder (restore original)
4. Compare all results
5. Choose best for production
6. Update RAG pipeline to use chosen builder

---

**Ready to start testing!** 🎯

Start with:

```bash
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini
python scripts/build_graph.py --clear --mode llamaindex
```
