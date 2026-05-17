import json
import requests


def bm25_search(query: str, questions: list[dict], top_k: int = 10) -> list[dict]:
    """Search questions using BM25 algorithm."""
    try:
        import jieba
        from rank_bm25 import BM25Okapi

        if not questions:
            return []

        tokenized_corpus = []
        for q in questions:
            tokens = list(jieba.cut(q.get("text", "")))
            tokenized_corpus.append(tokens)

        bm25 = BM25Okapi(tokenized_corpus)
        query_tokens = list(jieba.cut(query))
        scores = bm25.get_scores(query_tokens)

        scored = list(enumerate(scores))
        scored.sort(key=lambda x: -x[1])

        results = []
        for idx, score in scored:
            if score > 0:
                q = questions[idx].copy()
                q["relevance_score"] = round(float(score), 4)
                results.append(q)
                if len(results) >= top_k:
                    break
        return results
    except ImportError:
        # Fallback: simple keyword matching
        results = []
        query_lower = query.lower()
        for q in questions:
            text = q.get("text", "").lower()
            if query_lower in text:
                results.append(q)
        return results[:top_k]