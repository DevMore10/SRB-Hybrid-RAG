"""
Test Conversational RAG with LangGraph.

Demonstrates multi-turn conversations with memory.
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from retrieval import VectorRetriever, GraphRetriever, JinaReranker
from generation import GeminiClient
from orchestration import ConversationalRAG


def print_response(response: dict, query: str):
    """Pretty print response"""
    print("\n" + "="*80)
    print(f"QUERY: {query}")
    print("="*80)

    print(f"\nANSWER:")
    print(response["answer"])

    print(f"\nCONFIDENCE: {response['confidence']['overall']:.1%}")
    print(f"  - Retrieval Quality: {response['confidence']['retrieval_quality']:.1%}")
    print(f"  - Answer Grounding: {response['confidence']['answer_grounding']:.1%}")
    print(f"  - Citation Coverage: {response['confidence']['citation_coverage']:.1%}")

    print(f"\nSTRATEGY: {response['retrieval_strategy']}")
    print(f"REASON: {response['why_strategy']}")

    print(f"\nSOURCES: ({len(response['sources'])} chunks)")
    for i, src in enumerate(response['sources'][:3], 1):
        print(f"  [{i}] {src['database']} | Page {src['page']} | Score: {src['score']:.3f}")


def test_single_turn(rag: ConversationalRAG):
    """Test single query"""
    print("\n" + "#"*80)
    print("TEST 1: SINGLE-TURN QUERY")
    print("#"*80)

    query = "What is the attendance requirement for students?"
    response = rag.query(query, verbose=False)
    print_response(response, query)


def test_multi_turn(rag: ConversationalRAG):
    """Test multi-turn conversation with follow-ups"""
    print("\n" + "#"*80)
    print("TEST 2: MULTI-TURN CONVERSATION")
    print("#"*80)

    # Reset conversation
    rag.reset_conversation()

    # Turn 1
    query1 = "What is the GPA calculation method?"
    response1 = rag.query(query1, verbose=False)
    print_response(response1, query1)

    input("\n[Press Enter for follow-up question...]")

    # Turn 2 - Follow-up (should use context from Turn 1)
    query2 = "What is the passing GPA?"
    response2 = rag.query(query2, verbose=False)
    print_response(response2, query2)

    input("\n[Press Enter for another follow-up...]")

    # Turn 3 - Another follow-up
    query3 = "What happens if I fail?"
    response3 = rag.query(query3, verbose=False)
    print_response(response3, query3)


def test_context_switching(rag: ConversationalRAG):
    """Test switching topics mid-conversation"""
    print("\n" + "#"*80)
    print("TEST 3: CONTEXT SWITCHING")
    print("#"*80)

    # Reset
    rag.reset_conversation()

    # Topic 1: Attendance
    query1 = "What is the attendance policy?"
    response1 = rag.query(query1, verbose=False)
    print_response(response1, query1)

    input("\n[Press Enter to switch topic...]")

    # Topic 2: Completely different (should handle gracefully)
    query2 = "Who is the Vice Chancellor?"
    response2 = rag.query(query2, verbose=False)
    print_response(response2, query2)


def test_clarification(rag: ConversationalRAG):
    """Test vague follow-up questions"""
    print("\n" + "#"*80)
    print("TEST 4: VAGUE FOLLOW-UPS (Context Dependency)")
    print("#"*80)

    # Reset
    rag.reset_conversation()

    # Clear question
    query1 = "What courses are in B.Tech Computer Science first semester?"
    response1 = rag.query(query1, verbose=False)
    print_response(response1, query1)

    input("\n[Press Enter for vague follow-up...]")

    # Vague follow-up using "that"
    query2 = "What about second semester?"
    response2 = rag.query(query2, verbose=False)
    print_response(response2, query2)


def main():
    """Run conversational RAG tests"""

    print("="*80)
    print("CONVERSATIONAL RAG WITH LANGGRAPH")
    print("="*80)

    # Load environment
    load_dotenv()
    voyage_key = os.getenv("VOYAGE_API_KEY")
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_key = os.getenv("QDRANT_API_KEY")
    neo4j_uri = os.getenv("NEO4J_URI")
    neo4j_user = os.getenv("NEO4J_USERNAME")
    neo4j_pass = os.getenv("NEO4J_PASSWORD")
    jina_key = os.getenv("JINA_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    # Initialize components
    print("\nInitializing components...")
    vector = VectorRetriever(qdrant_url, qdrant_key, voyage_key)
    graph = GraphRetriever(neo4j_uri, neo4j_user, neo4j_pass)
    reranker = JinaReranker(jina_key)
    llm = GeminiClient(gemini_key)

    # Initialize Conversational RAG
    print("Building LangGraph workflow...")
    rag = ConversationalRAG(vector, graph, reranker, llm)
    print("[OK] Conversational RAG ready!\n")

    try:
        # Run tests
        test_single_turn(rag)

        input("\n\n[Press Enter to continue to multi-turn test...]")
        test_multi_turn(rag)

        input("\n\n[Press Enter to test context switching...]")
        test_context_switching(rag)

        input("\n\n[Press Enter to test vague follow-ups...]")
        test_clarification(rag)

        print("\n\n" + "="*80)
        print("ALL TESTS COMPLETED!")
        print("="*80)

        print("\nConversational RAG Features Demonstrated:")
        print("  [OK] Single-turn queries")
        print("  [OK] Multi-turn conversations with memory")
        print("  [OK] Context switching between topics")
        print("  [OK] Vague follow-up handling")
        print("  [OK] Confidence-based quality checks")
        print("  [OK] Full explainability (strategy, sources, decisions)")

        print("\nYour RAG system now has:")
        print("  - Conversation memory across turns")
        print("  - Context-aware query understanding")
        print("  - Automatic retry on low confidence")
        print("  - Decision path tracking")
        print("  - Multi-database fusion (Vector + Graph)")

    finally:
        # Cleanup
        graph.close()
        print("\n[Cleanup] Neo4j connection closed")

    return 0


if __name__ == "__main__":
    sys.exit(main())
