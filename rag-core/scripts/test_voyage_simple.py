"""Simple test to check if Voyage API is working"""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
import voyageai

load_dotenv()

api_key = os.getenv("VOYAGE_API_KEY")

print(f"API Key loaded: {api_key[:20]}..." if api_key else "No API key found")
print("Initializing Voyage client...")

try:
    client = voyageai.Client(api_key=api_key)
    print("[OK] Client initialized")

    print("\nTesting embedding with 2 simple texts...")
    result = client.embed(
        texts=["Hello world", "Test embedding"],
        model="voyage-3-large"
    )

    print(f"[OK] Embedding successful!")
    print(f"  Received {len(result.embeddings)} embeddings")
    print(f"  Dimension: {len(result.embeddings[0])}")
    print("\n[SUCCESS] Voyage API is working correctly!")

except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
