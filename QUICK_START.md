# NMIMS SRB RAG System - Quick Start Guide

## What You Have Now 🎉

A **complete, production-ready** Retrieval-Augmented Generation (RAG) system for the NMIMS Student Resource Book with:

### ✅ 7 Complete Phases

1. **Knowledge Graph (Neo4j)** - 1,301 nodes, 2,302 relationships
2. **Vector Search (Qdrant)** - 738 embedded chunks
3. **Hybrid Retrieval** - Smart fusion of vector + graph search
4. **LLM Generation (Gemini)** - Context-aware answer generation
5. **Explainability** - Confidence scores + source attribution
6. **LangGraph Orchestration** - Conversational workflow with memory
7. **FastAPI Backend** - REST API with session management

### 🚀 Start the API (3 Steps)

**Step 1: Install Dependencies**
```bash
cd rag-core
pip install -r requirements.txt
```

**Step 2: Configure Environment**
Make sure your `.env` file has all API keys:
- `QDRANT_URL` and `QDRANT_API_KEY`
- `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`
- `VOYAGE_API_KEY`
- `JINA_API_KEY`
- `GEMINI_API_KEY`

**Step 3: Start the Server**

**Windows:**
```bash
scripts\start_api.bat
```

**Linux/Mac:**
```bash
chmod +x scripts/start_api.sh
./scripts/start_api.sh
```

**Or directly:**
```bash
python -m api.app
```

The API will start at: **http://localhost:8000**

### 📚 View Documentation

Once the server is running, open your browser:

- **Swagger UI (Interactive)**: http://localhost:8000/docs
- **ReDoc (Detailed)**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### 🧪 Test the API

**Option 1: Use the Test Script**
```bash
python scripts/test_api.py
```

**Option 2: Try a Query with cURL**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the attendance requirement?"}'
```

**Option 3: Python**
```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"query": "What is the attendance requirement?"}
)

print(response.json()["answer"])
```

### 💬 Conversational Mode

**Start a conversation:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "student123",
    "query": "What is the attendance requirement?"
  }'
```

**Follow-up question:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "student123",
    "query": "Tell me more about exceptions to that policy"
  }'
```

The system remembers context from previous questions!

### 📊 System Statistics

Check system health and stats:

```bash
# Health check
curl http://localhost:8000/health

# System statistics
curl http://localhost:8000/stats

# Active sessions
curl http://localhost:8000/sessions
```

### 🎯 Example Queries

Try these questions:

**Policy Questions:**
- "What is the attendance requirement?"
- "How is GPA calculated?"
- "What are the examination guidelines?"

**Academic Questions:**
- "What courses are in Computer Science Semester 3?"
- "Show me all elective courses for MBA Tech"

**People & Committees:**
- "Who is the Vice Chancellor?"
- "Show me the Internal Complaints Committee members"

**Emergency Services:**
- "What are the emergency contact numbers?"
- "Where is Juhu Police Station?"

**Scholarships:**
- "What scholarships are available?"
- "Show me merit-based scholarships"

### 📁 Project Structure

```
rag-core/
├── api/                    # FastAPI backend
│   ├── app.py             # Main application
│   ├── models.py          # Request/response models
│   ├── session_manager.py # Session management
│   ├── README.md          # API documentation
│   └── EXAMPLES.md        # Usage examples
│
├── orchestration/         # LangGraph workflow
│   ├── state.py           # State schema
│   ├── nodes.py           # Workflow nodes
│   └── workflow.py        # Graph compilation
│
├── generation/            # LLM generation
│   ├── llm_client.py      # Gemini client
│   ├── context_builder.py # Context formatting
│   ├── prompts.py         # Prompt templates
│   └── explainability.py  # Confidence tracking
│
├── retrieval/             # Hybrid retrieval
│   ├── vector_retriever.py
│   ├── graph_retriever.py
│   ├── hybrid_retriever.py
│   └── reranker.py
│
├── ingestion/             # Data processing
├── storage/               # DB clients
├── graph/                 # Graph builders
└── scripts/               # Test scripts
```

### 🔧 Configuration

**Session Timeout:** 30 minutes (configurable in `api/session_manager.py`)

**CORS:** Enabled for all origins (change in `api/app.py` for production)

**Port:** 8000 (change with `--port` flag)

### 🐛 Troubleshooting

**API won't start:**
```bash
# Check if all dependencies are installed
pip install -r requirements.txt

# Verify .env file exists with all keys
cat .env
```

**Slow responses:**
- Normal: 10-15 seconds per query (includes API calls)
- Check your API key rate limits
- Monitor network connection

**Session not found:**
- Sessions expire after 30 minutes of inactivity
- Create a new session or use a different session_id

### 📈 Performance

- **Startup time:** 5-10 seconds
- **Query latency:** 10-15 seconds
- **Concurrent sessions:** Unlimited (memory permitting)
- **Database:**
  - Neo4j: 1,301 nodes, 2,302 relationships
  - Qdrant: 738 vectors in 2 collections

### 🎓 What Makes This System Special

1. **Hybrid Search** - Combines semantic (vector) and structured (graph) retrieval
2. **Multi-Turn Conversations** - Remembers context across questions
3. **Source Attribution** - Shows exactly where answers come from
4. **Confidence Scoring** - 4 metrics to measure answer quality
5. **Explainability** - Full transparency into the decision process
6. **Production Ready** - Error handling, validation, docs, tests

### 📖 Full Documentation

- **API Documentation:** `api/README.md`
- **Usage Examples:** `api/EXAMPLES.md`
- **Project Tracker:** `PROJECT_TRACKER.md` (complete development log)
- **Architecture:** See Phase 1-7 in PROJECT_TRACKER.md

### 🚢 Next Steps (Optional)

- [ ] Build an interactive CLI chat interface
- [ ] Create a Next.js frontend
- [ ] Deploy with Docker
- [ ] Add rate limiting and authentication
- [ ] Implement response caching

### 📞 Support

For issues or questions:
1. Check `api/README.md` for detailed documentation
2. Review `api/EXAMPLES.md` for usage patterns
3. Check logs in the terminal for error messages
4. Verify all environment variables are set correctly

---

**You're all set!** 🎉

Start the API and begin querying the NMIMS Student Resource Book!
