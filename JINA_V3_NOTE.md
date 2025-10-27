# Jina Reranker v3 - Future Upgrade Note

**Date:** 2025-10-26
**Status:** NOT available via Jina AI API yet

## Current Situation

We are using **`jina-reranker-v2-base-multilingual`** which works perfectly via the Jina AI API.

## Why Not v3?

Jina Reranker v3 is **NOT available via the Jina AI API** as of October 2025.

**API Error when attempting to use v3:**
```
Input tag 'jina-reranker-v3' does not match any of the expected tags
```

**Valid API models:**
- jina-reranker-v2-base-multilingual ✅ (current)
- jina-reranker-v1-tiny-en
- jina-reranker-v1-turbo-en
- jina-reranker-v1-base-en
- jina-colbert-v1-en
- jina-colbert-v2
- jina-reranker-m0

## v3 Benefits (when available)

- **+4.88% performance** on BEIR benchmark (61.94 vs 59.07)
- **Better multi-hop reasoning** (78.56 on HotpotQA)
- **Improved multilingual** (66.50 on MIRACL)
- **More efficient** (0.6B parameters, processes 64 docs simultaneously)

## Future Upgrade Path

When Jina AI releases v3 to their API:

1. Update `.env`:
   ```bash
   JINA_MODEL=jina-reranker-v3
   ```

2. No code changes needed - our implementation already supports dynamic model selection

3. Expected impact: ~5% better relevance scores

## Alternative: Self-Host v3 Now

If immediate v3 access is needed:
- Deploy `jinaai/jina-reranker-v3` from Hugging Face
- Requires GPU server (0.6B parameters)
- Update `reranker.py` to use local endpoint instead of Jina API
- More complex but provides v3 benefits today

## Recommendation

**Keep using v2** - it's working excellently and provides strong results. Monitor Jina AI announcements for v3 API release.
