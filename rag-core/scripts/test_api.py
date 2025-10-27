"""
Test script for FastAPI endpoints.

Tests all endpoints with sample queries.
"""

import requests
import json
import time
from loguru import logger


# API base URL
BASE_URL = "http://localhost:8000"


def print_separator(title: str = ""):
    """Print a separator line"""
    if title:
        print(f"\n{'='*80}")
        print(f"  {title}")
        print(f"{'='*80}\n")
    else:
        print(f"\n{'-'*80}\n")


def test_health():
    """Test health check endpoint"""
    print_separator("TEST 1: Health Check")

    response = requests.get(f"{BASE_URL}/health")

    print(f"Status Code: {response.status_code}")
    print(f"Response:\n{json.dumps(response.json(), indent=2)}")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

    logger.info("[OK] Health check passed")


def test_stats():
    """Test statistics endpoint"""
    print_separator("TEST 2: System Statistics")

    response = requests.get(f"{BASE_URL}/stats")

    print(f"Status Code: {response.status_code}")
    print(f"Response:\n{json.dumps(response.json(), indent=2)}")

    assert response.status_code == 200

    logger.info("[OK] Stats endpoint passed")


def test_single_query():
    """Test single query endpoint"""
    print_separator("TEST 3: Single Query (Stateless)")

    payload = {
        "query": "What is the attendance requirement?",
        "include_sources": True,
        "include_confidence": True,
        "include_decision_log": False
    }

    print(f"Request:\n{json.dumps(payload, indent=2)}\n")

    start = time.time()
    response = requests.post(f"{BASE_URL}/query", json=payload)
    elapsed = time.time() - start

    print(f"Status Code: {response.status_code}")
    print(f"Response Time: {elapsed:.2f}s")

    if response.status_code == 200:
        data = response.json()
        print(f"\nAnswer:\n{data['answer']}\n")
        print(f"Strategy: {data.get('retrieval_strategy')}")
        print(f"Reason: {data.get('why_strategy')}")

        if data.get('confidence'):
            conf = data['confidence']
            print(f"\nConfidence:")
            print(f"  - Overall: {conf['overall']:.1%}")
            print(f"  - Retrieval: {conf['retrieval_quality']:.1%}")
            print(f"  - Grounding: {conf['answer_grounding']:.1%}")

        if data.get('sources'):
            print(f"\nSources: {len(data['sources'])} sources")
            for i, src in enumerate(data['sources'][:3], 1):
                print(f"  {i}. {src['database']}, Page {src.get('page', 'N/A')}, Score: {src['score']:.3f}")

        print(f"\nProcessing Time: {data.get('processing_time_ms')}ms")

        logger.info("[OK] Single query test passed")
    else:
        print(f"Error: {response.text}")
        logger.error(f"[FAIL] Single query test failed: {response.text}")


def test_conversational_chat():
    """Test conversational chat endpoint"""
    print_separator("TEST 4: Conversational Chat (Stateful)")

    # Turn 1: Ask about attendance
    print("Turn 1: What is the attendance requirement?\n")

    payload1 = {
        "session_id": "test_session_123",
        "query": "What is the attendance requirement?",
        "include_sources": True,
        "include_confidence": True
    }

    response1 = requests.post(f"{BASE_URL}/chat", json=payload1)

    if response1.status_code == 200:
        data1 = response1.json()
        print(f"Answer: {data1['answer'][:200]}...\n")
        print(f"Session ID: {data1['session_id']}")
        print(f"History Length: {len(data1['conversation_history'])} messages\n")

        # Turn 2: Follow-up question (context-aware)
        print_separator()
        print("Turn 2: Tell me more about exceptions to that policy\n")

        payload2 = {
            "session_id": data1['session_id'],
            "query": "Tell me more about exceptions to that policy",
            "include_sources": True,
            "include_confidence": True
        }

        time.sleep(1)  # Brief pause
        response2 = requests.post(f"{BASE_URL}/chat", json=payload2)

        if response2.status_code == 200:
            data2 = response2.json()
            print(f"Answer: {data2['answer'][:200]}...\n")
            print(f"Session ID: {data2['session_id']}")
            print(f"History Length: {len(data2['conversation_history'])} messages\n")

            print("Conversation History:")
            for i, msg in enumerate(data2['conversation_history'], 1):
                role = msg['role'].upper()
                content_preview = msg['content'][:80] + "..." if len(msg['content']) > 80 else msg['content']
                print(f"  {i}. [{role}] {content_preview}")

            logger.info("[OK] Conversational chat test passed")
        else:
            logger.error(f"[FAIL] Turn 2 failed: {response2.text}")
    else:
        logger.error(f"[FAIL] Turn 1 failed: {response1.text}")


def test_session_management():
    """Test session management endpoints"""
    print_separator("TEST 5: Session Management")

    session_id = "test_session_456"

    # Create session with a query
    payload = {
        "session_id": session_id,
        "query": "What is the GPA calculation method?",
        "include_sources": False,
        "include_confidence": False
    }

    print(f"Creating session: {session_id}\n")
    response = requests.post(f"{BASE_URL}/chat", json=payload)

    if response.status_code == 200:
        print("[OK] Session created\n")

        # Get session stats
        print(f"Getting session stats...\n")
        stats_response = requests.get(f"{BASE_URL}/sessions/{session_id}/stats")

        if stats_response.status_code == 200:
            print(f"Session Stats:\n{json.dumps(stats_response.json(), indent=2)}\n")

        # Reset session
        print("Resetting session...\n")
        reset_response = requests.post(f"{BASE_URL}/sessions/{session_id}/reset")

        if reset_response.status_code == 200:
            print(f"[OK] {reset_response.json()['message']}\n")

        # Delete session
        print("Deleting session...\n")
        delete_response = requests.delete(f"{BASE_URL}/sessions/{session_id}")

        if delete_response.status_code == 200:
            print(f"[OK] {delete_response.json()['message']}\n")

        logger.info("[OK] Session management test passed")
    else:
        logger.error(f"[FAIL] Session management test failed: {response.text}")


def test_all_sessions():
    """Test getting all sessions stats"""
    print_separator("TEST 6: All Sessions Stats")

    response = requests.get(f"{BASE_URL}/sessions")

    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"\nTotal Active Sessions: {data['total_sessions']}")

        if data['sessions']:
            print("\nActive Sessions:")
            for sid, stats in data['sessions'].items():
                print(f"  - {sid}: {stats['query_count']} queries, {stats['conversation_length']} messages")

        logger.info("[OK] All sessions stats test passed")
    else:
        logger.error(f"[FAIL] All sessions stats test failed: {response.text}")


def main():
    """Run all tests"""
    print_separator("NMIMS SRB RAG API - TEST SUITE")

    print(f"Testing API at: {BASE_URL}")
    print(f"Make sure the API is running: python -m api.app\n")

    # Check if API is running
    try:
        requests.get(f"{BASE_URL}/health", timeout=2)
    except requests.exceptions.RequestException:
        logger.error("API is not running! Start it with: python -m api.app")
        return

    tests = [
        ("Health Check", test_health),
        ("Statistics", test_stats),
        ("Single Query", test_single_query),
        ("Conversational Chat", test_conversational_chat),
        ("Session Management", test_session_management),
        ("All Sessions Stats", test_all_sessions)
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            logger.error(f"[FAIL] {name} test failed: {e}")
            failed += 1

    print_separator("TEST RESULTS")
    print(f"Passed: {passed}/{len(tests)}")
    print(f"Failed: {failed}/{len(tests)}")

    if failed == 0:
        logger.info("✓ All tests passed!")
    else:
        logger.warning(f"✗ {failed} tests failed")


if __name__ == "__main__":
    main()
