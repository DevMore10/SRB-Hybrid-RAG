"""
Verify setup script to check all configurations and API connections.
Run this after initial setup to ensure everything is working.
"""

import sys
import os
from pathlib import Path

# Fix for Windows console encoding
if os.name == 'nt':
    import codecs
    sys.stdout.reconfigure(encoding='utf-8')

# Add parent directory to path so we can import config
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings


def verify_environment():
    """Verify all environment variables are set."""
    print("=" * 60)
    print("STEP 1: Verifying Environment Variables")
    print("=" * 60)

    try:
        settings = get_settings()
        print("✓ Configuration loaded successfully")

        # Check required fields
        checks = [
            ("Voyage API Key", settings.voyage_api_key, "pa-"),
            ("Gemini API Key", settings.gemini_api_key, "AIza"),
            ("Jina API Key", settings.jina_api_key, "jina_"),
            ("Qdrant URL", settings.qdrant_url, "https://"),
            ("Qdrant API Key", settings.qdrant_api_key, ""),
        ]

        all_valid = True
        for name, value, prefix in checks:
            if value and (not prefix or value.startswith(prefix)):
                print(f"✓ {name}: {'*' * 10}{value[-10:]}")
            else:
                print(f"✗ {name}: MISSING or INVALID")
                all_valid = False

        return all_valid

    except Exception as e:
        print(f"✗ Error loading configuration: {str(e)}")
        print("\nPlease ensure:")
        print("1. The .env file exists in rag-core/")
        print("2. All required variables are set")
        print("3. Check .env.example for required variables")
        return False


def verify_paths():
    """Verify all required directories exist."""
    print("\n" + "=" * 60)
    print("STEP 2: Verifying Directory Structure")
    print("=" * 60)

    try:
        settings = get_settings()

        paths_to_check = [
            ("Project Root", settings.project_root),
            ("Data Directory", settings.data_dir),
            ("Raw Data Directory", settings.raw_data_dir),
            ("Processed Data Directory", settings.processed_data_dir),
        ]

        for name, path in paths_to_check:
            if path.exists():
                print(f"✓ {name}: {path}")
            else:
                print(f"✗ {name}: NOT FOUND at {path}")

        # Check if PDF exists
        if settings.validate_pdf_exists():
            print(f"✓ PDF File: {settings.pdf_path}")
        else:
            print(f"⚠ PDF File: NOT FOUND at {settings.pdf_path}")
            print(f"  Please place SRB.pdf in {settings.raw_data_dir}")

        return True

    except Exception as e:
        print(f"✗ Error checking paths: {str(e)}")
        return False


def verify_voyage_api():
    """Test Voyage API connection."""
    print("\n" + "=" * 60)
    print("STEP 3: Testing Voyage API Connection")
    print("=" * 60)

    try:
        import voyageai
        from config import get_settings

        settings = get_settings()
        client = voyageai.Client(api_key=settings.voyage_api_key)

        # Test embedding
        test_text = "This is a test."
        result = client.embed([test_text], model=settings.voyage_model, input_type="document")

        if result.embeddings and len(result.embeddings[0]) == 1024:
            print(f"✓ Voyage API working")
            print(f"  Model: {settings.voyage_model}")
            print(f"  Embedding dimension: {len(result.embeddings[0])}")
            return True
        else:
            print(f"✗ Unexpected embedding dimension: {len(result.embeddings[0])}")
            return False

    except Exception as e:
        print(f"✗ Voyage API Error: {str(e)}")
        print("  Check your VOYAGE_API_KEY in .env")
        return False


def verify_gemini_api():
    """Test Gemini API connection."""
    print("\n" + "=" * 60)
    print("STEP 4: Testing Gemini API Connection")
    print("=" * 60)

    try:
        import google.generativeai as genai
        from config import get_settings

        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)

        # Test generation
        model = genai.GenerativeModel(settings.gemini_model)
        response = model.generate_content("Say 'API test successful' if you can read this.")

        if response.text:
            print(f"✓ Gemini API working")
            print(f"  Model: {settings.gemini_model}")
            print(f"  Test response: {response.text[:50]}...")
            return True
        else:
            print(f"✗ No response from Gemini")
            return False

    except Exception as e:
        print(f"✗ Gemini API Error: {str(e)}")
        print("  Check your GEMINI_API_KEY in .env")
        return False


def verify_qdrant_connection():
    """Test Qdrant connection."""
    print("\n" + "=" * 60)
    print("STEP 5: Testing Qdrant Connection")
    print("=" * 60)

    try:
        from qdrant_client import QdrantClient
        from config import get_settings

        settings = get_settings()

        # Check if URL is still placeholder
        if "your-cluster" in settings.qdrant_url:
            print("⚠ Qdrant URL is still the placeholder")
            print("  Please update QDRANT_URL in .env with your actual cluster URL")
            print("  Get it from: https://cloud.qdrant.io/")
            return False

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )

        # Test connection by getting collections
        collections = client.get_collections()
        print(f"✓ Qdrant connection successful")
        print(f"  URL: {settings.qdrant_url}")
        print(f"  Existing collections: {len(collections.collections)}")

        return True

    except Exception as e:
        print(f"✗ Qdrant Connection Error: {str(e)}")
        print("  Check your QDRANT_URL and QDRANT_API_KEY in .env")
        print("  Get credentials from: https://cloud.qdrant.io/")
        return False


def main():
    """Run all verification checks."""
    print("\n")
    print("+" + "=" * 58 + "+")
    print("|" + " " * 10 + "SRB RAG System - Setup Verification" + " " * 12 + "|")
    print("+" + "=" * 58 + "+")
    print()

    results = {
        "Environment": verify_environment(),
        "Paths": verify_paths(),
        "Voyage API": verify_voyage_api(),
        "Gemini API": verify_gemini_api(),
        "Qdrant": verify_qdrant_connection(),
    }

    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)

    for component, status in results.items():
        symbol = "✓" if status else "✗"
        print(f"{symbol} {component}: {'PASSED' if status else 'FAILED'}")

    all_passed = all(results.values())

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL CHECKS PASSED!")
        print("You're ready to proceed to Step 2: PDF Parser")
    else:
        print("⚠ SOME CHECKS FAILED")
        print("Please fix the issues above before proceeding")
    print("=" * 60)
    print()

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
