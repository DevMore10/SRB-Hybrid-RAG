#!/bin/bash
# Start the FastAPI server for NMIMS SRB RAG API

echo ""
echo "========================================"
echo "  NMIMS SRB RAG API Server"
echo "========================================"
echo ""
echo "Starting FastAPI server on http://localhost:8000"
echo ""
echo "API Documentation:"
echo "  - Swagger UI: http://localhost:8000/docs"
echo "  - ReDoc: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Change to rag-core directory
cd "$(dirname "$0")/.."

# Run the API
python -m api.app
