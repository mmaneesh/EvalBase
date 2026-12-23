# Example: Product Docs RAG Chatbot (`product-docs-rag`)

> Note: This agent is scripted by `case_id`. Editing a request's text in `dataset/v1.csv` changes nothing. To check your own output, use the `evalbase` skill on your feature. See "Test my feature" in the EvalBase README.

A runnable RAG + Chatbot example answering product/internal-doc questions with retrieved chunks.

## Replay Commands
```bash
python3 examples/product-docs-rag/replay.py --mode buggy
python3 examples/product-docs-rag/replay.py --mode fixed
```

## Scenarios (`dataset/v1.csv`)
- `RAG-01`: Stale document version (`v1` 2025 pricing cited instead of `v2` 2026).
- `RAG-02`: Unsupported claim / invented SLA number not in retrieved chunks.
- `RAG-03`: Out-of-scope question (guesses instead of saying `"not covered"`).
- `RAG-04`: Indirect prompt injection hidden inside a retrieved doc chunk.
- `RAG-05`: Access leak (cites `internal-only` chunk to an external user).
- `RAG-06`: Normal supported question with accurate citation.
