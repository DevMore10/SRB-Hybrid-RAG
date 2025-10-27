"""
Test multi-turn conversational RAG.

Demonstrates:
- Conversation memory across turns
- Context-aware follow-up questions
- Reference resolution ("it", "that", "what else")
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from loguru import logger

from orchestration import ConversationalRAG
from retrieval import VectorRetriever, GraphRetriever, JinaReranker
from generation import GeminiClient

# Load environment
load_dotenv()

def print_separator():
    print("\n" + "="*100 + "\n")

def print_response(turn: int, query: str, response: dict):
    """Print formatted response"""
    print(f"[TURN {turn}] USER: {query}")
    print_separator()

    print(f"ANSWER:\n{response['answer']}")
    print_separator()

    confidence = response['confidence']
    print(f"CONFIDENCE: {confidence['overall']:.1%}")
    print(f"  - Retrieval Quality: {confidence['retrieval_quality']:.1%}")
    print(f"  - Answer Grounding: {confidence['answer_grounding']:.1%}")
    print(f"  - Citation Coverage: {confidence['citation_coverage']:.1%}")
    print_separator()

    print(f"STRATEGY: {response['retrieval_strategy']}")
    print(f"WHY: {response['why_strategy']}")
    print_separator()

def main():
    """Test multi-turn conversation"""

    logger.info("Initializing conversational RAG system...")

    # Initialize components
    vector_retriever = VectorRetriever(
        qdrant_url=os.getenv("QDRANT_URL"),
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        voyage_api_key=os.getenv("VOYAGE_API_KEY")
    )

    graph_retriever = GraphRetriever(
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_username=os.getenv("NEO4J_USERNAME"),
        neo4j_password=os.getenv("NEO4J_PASSWORD")
    )

    reranker = JinaReranker(
        api_key=os.getenv("JINA_API_KEY")
    )

    llm_client = GeminiClient(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    # Create conversational RAG
    rag = ConversationalRAG(
        vector_retriever=vector_retriever,
        graph_retriever=graph_retriever,
        reranker=reranker,
        llm_client=llm_client
    )

    logger.info("System ready. Starting multi-turn conversation...\n")

    # Conversation scenario: Student asking about CS 101
    conversations = [
        # Turn 1: Initial question about a course
        "What is CS 101 about?",

        # Turn 2: Follow-up using "it" (reference resolution)
        "What are the prerequisites for it?",

        # Turn 3: Follow-up using "that course" (reference resolution)
        "When is that course offered?",

        # Turn 4: New topic - attendance policy
        "What is the attendance requirement?",

        # Turn 5: Follow-up to attendance using "more" (context-aware)
        "Tell me more about exceptions to that policy"
    ]

    # Run conversation
    for turn, query in enumerate(conversations, 1):
        response = rag.query(query, verbose=False)
        print_response(turn, query, response)

    # Show full conversation history
    print("\n" + "="*100)
    print("FULL CONVERSATION HISTORY")
    print("="*100 + "\n")

    history = rag.get_history()
    for i, msg in enumerate(history, 1):
        print(f"[{i}] {msg.role.upper()}: {msg.content[:150]}...")
        print()

    logger.info(f"\n[OK] Multi-turn conversation test complete! ({len(history)} messages in history)")

    # Test reset
    print("\n" + "="*100)
    print("TESTING CONVERSATION RESET")
    print("="*100 + "\n")

    rag.reset_conversation()
    logger.info("Conversation history cleared")

    # Verify reset
    history_after = rag.get_history()
    logger.info(f"History length after reset: {len(history_after)}")

    if len(history_after) == 0:
        logger.info("[OK] Conversation reset successful!")
    else:
        logger.error("[ERROR] Conversation reset failed!")

if __name__ == "__main__":
    main()
