"""
Test Jina Reranker v3 API directly.
"""

import os
import sys
from pathlib import Path
import requests
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
load_dotenv()
jina_key = os.getenv("JINA_API_KEY")

print("="*80)
print("JINA RERANKER V3 API TEST")
print("="*80)

# Test data
query = "What is the attendance requirement?"
documents = [
    "Students must maintain 80% attendance in all courses.",
    "The library is open from 9 AM to 9 PM on weekdays.",
    "100% attendance is mandatory for lab sessions.",
    "GPA calculation is based on credit-weighted grades."
]

print(f"\nQuery: {query}")
print(f"Documents: {len(documents)}")

# Test with v2
print("\n" + "-"*80)
print("TEST 1: Jina Reranker v2 (baseline)")
print("-"*80)

payload_v2 = {
    "model": "jina-reranker-v2-base-multilingual",
    "query": query,
    "documents": documents,
    "top_n": 3
}

headers = {
    "Authorization": f"Bearer {jina_key}",
    "Content-Type": "application/json"
}

try:
    response_v2 = requests.post(
        "https://api.jina.ai/v1/rerank",
        headers=headers,
        json=payload_v2,
        timeout=30
    )
    print(f"Status Code: {response_v2.status_code}")

    if response_v2.status_code == 200:
        result = response_v2.json()
        print(f"[OK] SUCCESS - Reranked {len(result['results'])} results")
        for i, item in enumerate(result['results'], 1):
            idx = item['index']
            score = item['relevance_score']
            print(f"  [{i}] Doc {idx}: {score:.4f} - {documents[idx][:60]}...")
    else:
        print(f"[FAILED]")
        print(f"Response: {response_v2.text}")

except Exception as e:
    print(f"[ERROR]: {e}")

# Test with v3
print("\n" + "-"*80)
print("TEST 2: Jina Reranker v3 (new)")
print("-"*80)

payload_v3 = {
    "model": "jina-reranker-v3",
    "query": query,
    "documents": documents,
    "top_n": 3
}

try:
    response_v3 = requests.post(
        "https://api.jina.ai/v1/rerank",
        headers=headers,
        json=payload_v3,
        timeout=30
    )
    print(f"Status Code: {response_v3.status_code}")

    if response_v3.status_code == 200:
        result = response_v3.json()
        print(f"[OK] SUCCESS - Reranked {len(result['results'])} results")
        for i, item in enumerate(result['results'], 1):
            idx = item['index']
            score = item['relevance_score']
            print(f"  [{i}] Doc {idx}: {score:.4f} - {documents[idx][:60]}...")
    else:
        print(f"[FAILED]")
        print(f"Response: {response_v3.text}")

except Exception as e:
    print(f"[ERROR]: {e}")

# Test with return_documents flag
print("\n" + "-"*80)
print("TEST 3: Jina Reranker v3 with return_documents=False")
print("-"*80)

payload_v3_no_docs = {
    "model": "jina-reranker-v3",
    "query": query,
    "documents": documents,
    "top_n": 3,
    "return_documents": False  # Explicitly set
}

try:
    response_v3_no_docs = requests.post(
        "https://api.jina.ai/v1/rerank",
        headers=headers,
        json=payload_v3_no_docs,
        timeout=30
    )
    print(f"Status Code: {response_v3_no_docs.status_code}")

    if response_v3_no_docs.status_code == 200:
        result = response_v3_no_docs.json()
        print(f"[OK] SUCCESS - Reranked {len(result['results'])} results")
        for i, item in enumerate(result['results'], 1):
            idx = item['index']
            score = item['relevance_score']
            print(f"  [{i}] Doc {idx}: {score:.4f} - {documents[idx][:60]}...")
    else:
        print(f"[FAILED]")
        print(f"Response: {response_v3_no_docs.text}")

except Exception as e:
    print(f"[ERROR]: {e}")

print("\n" + "="*80)
print("TEST COMPLETE")
print("="*80)
