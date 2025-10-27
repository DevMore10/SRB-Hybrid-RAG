# NMIMS SRB RAG API

FastAPI backend for the NMIMS Student Resource Book Retrieval-Augmented Generation system.

## Features

- **Single Query Endpoint** (`/query`) - Stateless queries without conversation history
- **Conversational Chat Endpoint** (`/chat`) - Stateful multi-turn conversations with session management
- **Session Management** - Automatic session creation, timeout, and cleanup
- **Health Monitoring** - Health check and system statistics endpoints
- **Source Attribution** - Transparent source tracking (Vector DB vs Knowledge Graph)
- **Confidence Scoring** - Quality metrics for every response
- **CORS Support** - Cross-origin requests enabled
- **Auto-generated Documentation** - OpenAPI/Swagger UI at `/docs`

## Architecture

```
FastAPI Backend
│
├── Session Manager (30min timeout)
│   └── Conversational RAG instances per session
│
├── Endpoints
│   ├── /query (POST) - Single query
│   ├── /chat (POST) - Conversational query
│   ├── /health (GET) - Health check
│   ├── /stats (GET) - System statistics
│   ├── /sessions (GET) - All sessions stats
│   ├── /sessions/{id}/stats (GET) - Session stats
│   ├── /sessions/{id}/reset (POST) - Reset conversation
│   └── /sessions/{id} (DELETE) - Delete session
│
└── RAG Pipeline
    ├── Vector Retriever (Qdrant)
    ├── Graph Retriever (Neo4j)
    ├── Hybrid Fusion
    ├── Jina Reranker
    ├── Gemini LLM
    └── Explainability Tracker
```

## Installation

### Prerequisites

- Python 3.11+
- All RAG components configured (.env file)
- Neo4j AuraDB running
- Qdrant Cloud running

### Install Dependencies

```bash
pip install -r requirements.txt
```

Required packages:
- `fastapi>=0.115.0`
- `uvicorn[standard]>=0.32.0`
- `python-multipart>=0.0.9`

## Running the API

### Development Mode (with auto-reload)

```bash
# From rag-core directory
python -m api.app
```

Or with uvicorn directly:

```bash
uvicorn api.app:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
uvicorn api.app:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at: `http://localhost:8000`

## API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## API Endpoints

### 1. Single Query (Stateless)

**POST** `/query`

Process a single question without conversation history.

**Request:**
```json
{
  "query": "What is the attendance requirement?",
  "include_sources": true,
  "include_confidence": true,
  "include_decision_log": false
}
```

**Response:**
```json
{
  "answer": "The attendance requirements are as follows: ...",
  "confidence": {
    "retrieval_quality": 0.514,
    "answer_grounding": 1.0,
    "citation_coverage": 0.875,
    "overall": 0.806
  },
  "sources": [
    {
      "index": 1,
      "source_type": "vector",
      "database": "Qdrant Vector Database",
      "page": 10,
      "score": 0.587
    }
  ],
  "retrieval_strategy": "vector",
  "why_strategy": "General policy question -> Vector search for semantic similarity",
  "processing_time_ms": 4523
}
```

### 2. Conversational Chat (Stateful)

**POST** `/chat`

Multi-turn conversation with session management.

**Request (Turn 1):**
```json
{
  "session_id": "user123",
  "query": "What is the attendance requirement?",
  "include_sources": true,
  "include_confidence": true,
  "reset_conversation": false
}
```

**Request (Turn 2 - Follow-up):**
```json
{
  "session_id": "user123",
  "query": "Tell me more about exceptions to that policy",
  "include_sources": true,
  "include_confidence": true
}
```

**Response:**
```json
{
  "session_id": "user123",
  "answer": "Exceptions to the attendance policy can be made for...",
  "confidence": { ... },
  "sources": [ ... ],
  "retrieval_strategy": "vector",
  "why_strategy": "General policy question -> Vector search",
  "conversation_history": [
    {
      "role": "user",
      "content": "What is the attendance requirement?",
      "timestamp": null
    },
    {
      "role": "assistant",
      "content": "The attendance requirements are...",
      "timestamp": null
    },
    {
      "role": "user",
      "content": "Tell me more about exceptions to that policy",
      "timestamp": null
    },
    {
      "role": "assistant",
      "content": "Exceptions to the attendance policy...",
      "timestamp": null
    }
  ],
  "processing_time_ms": 5234
}
```

### 3. Health Check

**GET** `/health`

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-10-27T11:30:00",
  "components": {
    "vector_database": "healthy",
    "knowledge_graph": "healthy",
    "llm": "healthy",
    "reranker": "healthy"
  }
}
```

### 4. System Statistics

**GET** `/stats`

**Response:**
```json
{
  "knowledge_graph": {
    "nodes": 1301,
    "relationships": 2302,
    "entity_types": 10
  },
  "vector_database": {
    "total_vectors": 738,
    "collections": 2,
    "table_chunks": 102,
    "text_chunks": 636
  },
  "uptime_seconds": 3600.5
}
```

### 5. Session Management

#### Get All Sessions

**GET** `/sessions`

```json
{
  "total_sessions": 2,
  "sessions": {
    "user123": {
      "session_id": "user123",
      "created_at": "2025-10-27T11:00:00",
      "last_accessed": "2025-10-27T11:15:00",
      "query_count": 5,
      "conversation_length": 10
    }
  }
}
```

#### Get Session Stats

**GET** `/sessions/{session_id}/stats`

#### Reset Session

**POST** `/sessions/{session_id}/reset`

Clears conversation history but keeps session active.

#### Delete Session

**DELETE** `/sessions/{session_id}`

Removes session and conversation history.

## Testing

Run the test suite:

```bash
# Make sure API is running first
python scripts/test_api.py
```

Tests include:
- Health check
- System statistics
- Single query (stateless)
- Conversational chat (stateful)
- Session management
- All sessions stats

## Configuration

Environment variables (in `.env`):

```bash
# Qdrant
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your_qdrant_key

# Neo4j
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password

# Voyage AI
VOYAGE_API_KEY=your_voyage_key

# Jina AI
JINA_API_KEY=your_jina_key

# Google Gemini
GEMINI_API_KEY=your_gemini_key
```

## Session Management

- **Timeout**: 30 minutes of inactivity
- **Cleanup**: Automatic removal of expired sessions
- **Isolation**: Each session has its own conversation history
- **Session ID**: Can be user-provided or auto-generated (UUID)

## Error Handling

All endpoints return structured error responses:

```json
{
  "error": "InternalServerError",
  "message": "Error description",
  "detail": "Detailed error information",
  "timestamp": "2025-10-27T11:30:00"
}
```

## Performance

- **Query Time**: 10-15 seconds per query
  - Vector search: ~2-3s
  - Graph search: ~0.3s
  - Reranking: ~2-3s
  - LLM generation: ~2-3s
  - Network overhead: ~1-2s

- **Throughput**: Depends on LLM API rate limits
- **Concurrent Sessions**: Limited by memory (each session ~10-50MB)

## CORS Configuration

CORS is enabled for all origins in development:

```python
allow_origins=["*"]
```

**Production**: Replace with specific allowed origins:

```python
allow_origins=[
    "https://your-frontend.com",
    "https://nmims.edu"
]
```

## Production Deployment

### Using Uvicorn with Workers

```bash
uvicorn api.app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --log-level info
```

### Using Gunicorn + Uvicorn Workers

```bash
gunicorn api.app:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120
```

### Docker

See `Dockerfile` in project root (to be created).

## Monitoring

- Health check endpoint: `/health`
- System stats: `/stats`
- Session stats: `/sessions`
- Logs: Loguru output to console

## Security Considerations

1. **API Keys**: Never commit `.env` file
2. **CORS**: Configure allowed origins for production
3. **Rate Limiting**: Add rate limiting middleware (not implemented yet)
4. **Authentication**: Add JWT authentication for production (not implemented yet)
5. **Input Validation**: All inputs validated with Pydantic models

## Next Steps

- [ ] Add rate limiting (e.g., slowapi)
- [ ] Add authentication (JWT tokens)
- [ ] Add Redis for distributed session storage
- [ ] Add response caching
- [ ] Add query analytics/logging
- [ ] Add streaming responses (SSE)
- [ ] Add batch query endpoint
- [ ] Add WebSocket support for real-time chat

## License

Internal NMIMS project - All rights reserved
