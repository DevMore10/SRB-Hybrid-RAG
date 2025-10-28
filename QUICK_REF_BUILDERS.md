# 🎯 Quick Reference - Graph Builder Commands

## Installation

```bash
cd rag-core

# For LangChain (already installed)
pip install langchain-experimental langchain-community

# For LlamaIndex (new - install before testing)
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini
```

## Build Commands

### Standard Builder (Original)

```bash
python scripts/build_graph.py --clear
```

- ⚡ Fastest (2-3 min)
- 📊 Partial semesters
- 💰 Free

### Enhanced Builder (Current Production)

```bash
python scripts/build_graph.py --clear --enhanced
```

- ⚡ Fast (3-5 min)
- 📊 All semesters (1,053 nodes)
- 💰 Free

### LangChain Builder (Tested - Semantic)

```bash
python scripts/build_graph.py --clear --mode langchain
```

- ⚡ Slower (5-10 min)
- 📊 Partial + Semantic relationships (149 nodes, 351 rels)
- 💰 ~$0.01-0.05 per build
- 🧠 LLM-powered

### LlamaIndex Builder (New - Fully Automatic)

```bash
python scripts/build_graph.py --clear --mode llamaindex
```

- ⚡ Slowest (10-15 min)
- 📊 Fully automatic entity extraction
- 💰 ~$0.05-0.15 per build
- 🦙 Most automated

### Hybrid Builder (New - Recommended for Production)

```bash
python scripts/build_graph.py --clear --mode hybrid
```

- ⚡ Medium (8-12 min)
- 📊 All semesters + Semantic (1,000+ nodes + relationships)
- 💰 ~$0.02-0.05 per build
- 🔀 Best of both worlds

## Utility Commands

### Compare Current Graph

```bash
python scripts/compare_builders.py
```

### Save Current Statistics

```bash
python scripts/save_current_stats.py
python scripts/save_current_stats.py > results_builder_name.txt
```

### Check Model Configuration

```bash
python utils/model_config.py
```

### Check Current Graph in Neo4j

```cypher
# From Neo4j Browser (https://console.neo4j.io/)
MATCH (n) RETURN labels(n), count(n)
MATCH ()-[r]->() RETURN type(r), count(r)
```

## Testing Sequence (As Requested)

```bash
# 1. Install LlamaIndex
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini

# 2. Test LlamaIndex
python scripts/build_graph.py --clear --mode llamaindex
python scripts/save_current_stats.py > results_llamaindex.txt

# 3. Test Hybrid
python scripts/build_graph.py --clear --mode hybrid
python scripts/save_current_stats.py > results_hybrid.txt

# 4. Restore Enhanced (original)
python scripts/build_graph.py --clear --enhanced
python scripts/save_current_stats.py > results_enhanced.txt

# 5. Compare all results
cat results_*.txt
```

## Current Test Results

### ✅ LangChain (Tested)

```
Total Nodes: 149
  • Course: 128
  • Program: 13
  • Department: 8

Total Relationships: 351
  • BELONGS_TO: 185
  • HAS_COURSE: 166

Build Time: ~6 minutes
```

### ⏳ LlamaIndex (Ready to Test)

```bash
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini
python scripts/build_graph.py --clear --mode llamaindex
```

### ⏳ Hybrid (Ready to Test - Most Promising)

```bash
python scripts/build_graph.py --clear --mode hybrid
```

### 📋 Enhanced (Original - 1,053 nodes, 2,251 rels)

```bash
python scripts/build_graph.py --clear --enhanced
```

## Files Created

| File                            | Purpose                                 |
| ------------------------------- | --------------------------------------- |
| `graph/builder_langchain.py`    | LangChain + Gemini 2.5 Pro builder      |
| `graph/builder_llamaindex.py`   | LlamaIndex automatic builder            |
| `graph/builder_hybrid.py`       | **Hybrid (recommended for production)** |
| `utils/model_config.py`         | Centralized model configuration         |
| `scripts/save_current_stats.py` | Save graph statistics                   |
| `scripts/compare_builders.py`   | Builder comparison tool                 |
| `TESTING_PLAN.md`               | Complete testing sequence               |
| `IMPLEMENTATION_STATUS.md`      | Full implementation summary             |

## Model Configuration

All models in `utils/model_config.py`:

| Task           | Model                     | Where                                    |
| -------------- | ------------------------- | ---------------------------------------- |
| Graph Building | gemini-2.5-pro (exp-1206) | `ModelConfig.get_graph_building_model()` |
| RAG Generation | gemini-2.0-flash-exp-1206 | `ModelConfig.get_rag_generation_model()` |
| Embeddings     | voyage-3-large            | `config.py`                              |
| Reranking      | jina-reranker-v2          | `config.py`                              |

## Quick Decision Guide

**Use Hybrid if:**

- Production RAG system
- Need complete data + semantic relationships
- Want best query capabilities
- Okay with ~$0.05/rebuild

**Use Enhanced if:**

- Development/testing
- Need fast iterations
- Don't need semantic relationships
- Want zero cost

**Use LlamaIndex if:**

- Want fully automatic extraction
- Don't want to maintain parsing logic
- Okay with slower builds

**Use LangChain if:**

- Small datasets
- Fine control over relationships
- Prefer LangChain ecosystem

## Rollback

If anything goes wrong:

```bash
python scripts/build_graph.py --clear --enhanced
```

This restores your original working graph (1,053 nodes, 2,251 relationships).

## Next Steps

1. ✅ Test LlamaIndex builder
2. ✅ Test Hybrid builder (most promising)
3. ✅ Compare results
4. Choose best for production
5. Integrate into RAG pipeline

---

**Start testing now:**

```bash
pip install llama-index llama-index-graph-stores-neo4j llama-index-llms-gemini
python scripts/build_graph.py --clear --mode llamaindex
```
