# API Usage Examples

Quick examples for testing the NMIMS SRB RAG API endpoints.

## Using cURL

### 1. Health Check

```bash
curl http://localhost:8000/health
```

### 2. System Statistics

```bash
curl http://localhost:8000/stats
```

### 3. Single Query (Stateless)

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the attendance requirement?",
    "include_sources": true,
    "include_confidence": true
  }'
```

### 4. Conversational Chat - Turn 1

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo_user",
    "query": "What is the attendance requirement?",
    "include_sources": true,
    "include_confidence": true
  }'
```

### 5. Conversational Chat - Turn 2 (Follow-up)

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo_user",
    "query": "Tell me more about exceptions to that policy",
    "include_sources": true,
    "include_confidence": true
  }'
```

### 6. Get Session Stats

```bash
curl http://localhost:8000/sessions/demo_user/stats
```

### 7. Get All Sessions

```bash
curl http://localhost:8000/sessions
```

### 8. Reset Session

```bash
curl -X POST http://localhost:8000/sessions/demo_user/reset
```

### 9. Delete Session

```bash
curl -X DELETE http://localhost:8000/sessions/demo_user
```

---

## Using Python Requests

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# Single query
response = requests.post(
    f"{BASE_URL}/query",
    json={
        "query": "What is the attendance requirement?",
        "include_sources": True,
        "include_confidence": True
    }
)

data = response.json()
print(f"Answer: {data['answer']}")
print(f"Confidence: {data['confidence']['overall']:.1%}")
```

## Using JavaScript (Fetch API)

```javascript
const BASE_URL = "http://localhost:8000";

// Single query
async function query(question) {
  const response = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      query: question,
      include_sources: true,
      include_confidence: true
    })
  });

  const data = await response.json();
  console.log('Answer:', data.answer);
  console.log('Confidence:', data.confidence.overall);
  return data;
}

query("What is the attendance requirement?");
```

## Using Postman

### Import Collection

Create a new Postman collection with these endpoints:

**1. Health Check**
- Method: GET
- URL: `http://localhost:8000/health`

**2. Single Query**
- Method: POST
- URL: `http://localhost:8000/query`
- Body (JSON):
```json
{
  "query": "What is the attendance requirement?",
  "include_sources": true,
  "include_confidence": true
}
```

**3. Chat**
- Method: POST
- URL: `http://localhost:8000/chat`
- Body (JSON):
```json
{
  "session_id": "{{session_id}}",
  "query": "What is the attendance requirement?",
  "include_sources": true,
  "include_confidence": true
}
```

**Environment Variables:**
- `base_url`: `http://localhost:8000`
- `session_id`: `demo_user` (or any string)

---

## Sample Queries

Try these questions with your RAG system:

### Policy Questions (Vector Search)
- "What is the attendance requirement?"
- "How is GPA calculated?"
- "What are the examination guidelines?"
- "What is the late submission policy?"
- "How many credits do I need to graduate?"

### Academic Questions (Hybrid Search)
- "What courses are in Computer Science Semester 3?"
- "Show me all elective courses for MBA Tech"
- "What is the credit structure for first year B.Tech?"

### People & Committee Questions (Graph Search)
- "Who is the Vice Chancellor?"
- "Show me the Internal Complaints Committee members"
- "Who chairs the Anti-Ragging Squad?"

### Emergency & Contact Questions (Graph Search)
- "What are the emergency contact numbers?"
- "Where is Juhu Police Station?"
- "Show me all hospitals near campus"

### Scholarship Questions (Graph Search)
- "What scholarships are available?"
- "Show me merit-based scholarships"
- "UGC scholarship eligibility criteria"

### Follow-up Questions (Conversational)
After asking "What is the attendance requirement?":
- "Tell me more about that"
- "What are the exceptions?"
- "How does it apply to B.Tech students?"
- "Can you give me more details?"

---

## Response Format

All endpoints return JSON responses:

### Success Response
```json
{
  "answer": "The attendance requirements are as follows...",
  "confidence": {
    "retrieval_quality": 0.514,
    "answer_grounding": 1.0,
    "citation_coverage": 0.875,
    "overall": 0.806
  },
  "sources": [...],
  "retrieval_strategy": "vector",
  "why_strategy": "General policy question -> Vector search",
  "processing_time_ms": 4523
}
```

### Error Response
```json
{
  "error": "InternalServerError",
  "message": "Error description",
  "detail": "Detailed information",
  "timestamp": "2025-10-27T11:30:00"
}
```

---

## Tips

1. **Session Management**: Use meaningful session IDs like user IDs or email addresses
2. **Follow-ups**: Reference previous context using words like "it", "that", "those"
3. **Confidence Scores**: Scores below 50% indicate uncertain answers
4. **Source Attribution**: Check which database (Vector vs Graph) provided the answer
5. **Processing Time**: Typical queries take 10-15 seconds due to API calls

---

## Troubleshooting

### API Not Responding
```bash
# Check if API is running
curl http://localhost:8000/health

# If not, start it
python -m api.app
```

### Session Not Found
- Session may have expired (30min timeout)
- Create a new session or use a different session ID

### Slow Responses
- Normal processing time: 10-15 seconds
- Check API key rate limits
- Monitor system resources

### CORS Errors (from Browser)
- CORS is enabled for all origins in development
- For production, configure allowed origins in `api/app.py`
