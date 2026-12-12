import math
import re
import logging
from collections import Counter
from typing import List, Dict, Any, Optional

logger = logging.getLogger("civicai.similarity")

# Explicit Threshold Constants as required by PROJECT.md
MERGE_THRESHOLD = 0.85      # >= 0.85 -> Likely duplicate, auto-merge into existing Incident
RELATED_THRESHOLD = 0.70    # 0.70 - 0.85 -> Related, surface as similar but do NOT auto-merge


def calculate_cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Calculates cosine similarity between two float vectors."""
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm_a = math.sqrt(sum(a * a for a, b in zip(vec1, vec2)))
    norm_b = math.sqrt(sum(b * b for a, b in zip(vec1, vec2)))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot_product / (norm_a * norm_b)


# ============================================================================
# Proactive TF-IDF + Cosine Fallback Engine
# ============================================================================

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "is", "are", "was", "were", "been", "be", "has", "have", "had", "do",
    "does", "did", "not", "this", "that", "these", "those", "it", "its", "there", "their",
    "our", "we", "i", "you", "they", "he", "she", "as", "about", "into", "through", "over",
    "after", "since", "very", "too", "more", "most", "so", "some", "any", "no", "just"
}


def tokenize_and_stem(text: str) -> List[str]:
    """Tokenizes and cleans text, generating word unigrams and character/word bigrams for high-recall civic matching."""
    text_clean = re.sub(r"[^\w\s]", " ", text.lower())
    raw_tokens = [t for t in text_clean.split() if len(t) >= 2]
    
    tokens: List[str] = []
    for t in raw_tokens:
        if t in STOPWORDS:
            continue
        # Suffix stripping
        for suffix in ("ing", "tion", "tions", "s", "ed", "ment", "age"):
            if t.endswith(suffix) and len(t) > len(suffix) + 2:
                t = t[:-len(suffix)]
                break
        tokens.append(t)

    # Add bigrams for high-precision matching (e.g. "water outage", "bus stand", "main road")
    bigrams = [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


def compute_tfidf_vector(tokens: List[str], idf_dict: Dict[str, float]) -> Dict[str, float]:
    """Computes TF-IDF weights for a tokenized text."""
    tf = Counter(tokens)
    total_tokens = max(len(tokens), 1)
    vec: Dict[str, float] = {}
    for term, count in tf.items():
        idf = idf_dict.get(term, 1.5)
        vec[term] = (count / total_tokens) * idf
    return vec


def tfidf_cosine_similarity(vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
    """Computes cosine similarity between two sparse TF-IDF dictionaries."""
    common_keys = set(vec1.keys()).intersection(set(vec2.keys()))
    if not common_keys:
        return 0.0
    dot_prod = sum(vec1[k] * vec2[k] for k in common_keys)
    norm1 = math.sqrt(sum(v * v for v in vec1.values()))
    norm2 = math.sqrt(sum(v * v for v in vec2.values()))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return dot_prod / (norm1 * norm2)


# ============================================================================
# Main Search Function
# ============================================================================

def search_similar_complaints(
    client,
    target_complaint_id: Optional[str],
    target_text: str,
    target_embedding: Optional[List[float]],
    department: Optional[str] = None,
    limit: int = 15
) -> List[Dict[str, Any]]:
    """
    Searches for similar complaints using pgvector embedding cosine similarity first.
    If embeddings/RPC are unavailable, seamlessly executes the deterministic TF-IDF fallback.
    Returns list of matches sorted by similarity descending.
    """
    matches: List[Dict[str, Any]] = []

    # 1. Try Supabase pgvector RPC search if embedding is available
    if target_embedding and len(target_embedding) == 768:
        try:
            rpc_res = client.rpc("match_complaints", {
                "query_embedding": target_embedding,
                "match_threshold": 0.0,
                "match_count": limit + 2,
                "filter_department": department
            }).execute()

            if rpc_res.data:
                for row in rpc_res.data:
                    if target_complaint_id and str(row.get("id")) == str(target_complaint_id):
                        continue
                    matches.append({
                        "id": str(row["id"]),
                        "complaint_text": row.get("complaint_text", ""),
                        "location": row.get("location"),
                        "category": row.get("category"),
                        "department": row.get("department"),
                        "priority": row.get("priority"),
                        "severity": row.get("severity"),
                        "status": row.get("status"),
                        "incident_id": str(row["incident_id"]) if row.get("incident_id") else None,
                        "created_at": row.get("created_at"),
                        "similarity": round(float(row.get("similarity", 0.0)), 4),
                        "engine": "pgvector_gemini"
                    })
                if matches:
                    matches.sort(key=lambda x: x["similarity"], reverse=True)
                    return matches[:limit]
        except Exception as rpc_err:
            logger.info(f"pgvector RPC call failed or not configured: {rpc_err}. Falling back to Python similarity engine.")

    # 2. Fetch candidates from Supabase
    try:
        query = client.table("complaints").select(
            "id, complaint_text, location, category, department, priority, severity, status, incident_id, embedding, created_at"
        )
        if department:
            query = query.eq("department", department)
        query = query.order("created_at", desc=True).limit(100)
        res = query.execute()
        candidates = res.data or []
    except Exception as fetch_err:
        logger.error(f"Failed to fetch candidate complaints for similarity: {fetch_err}")
        return []

    # Filter out current complaint
    filtered_candidates = [c for c in candidates if str(c.get("id")) != str(target_complaint_id)]
    if not filtered_candidates:
        return []

    # 3. If target has embedding and candidates have embeddings, compute vector cosine similarity
    if target_embedding and any(c.get("embedding") for c in filtered_candidates):
        for cand in filtered_candidates:
            cand_emb = cand.get("embedding")
            if cand_emb and isinstance(cand_emb, list) and len(cand_emb) == len(target_embedding):
                sim = calculate_cosine_similarity(target_embedding, cand_emb)
                matches.append({
                    "id": str(cand["id"]),
                    "complaint_text": cand.get("complaint_text", ""),
                    "location": cand.get("location"),
                    "category": cand.get("category"),
                    "department": cand.get("department"),
                    "priority": cand.get("priority"),
                    "severity": cand.get("severity"),
                    "status": cand.get("status"),
                    "incident_id": str(cand["incident_id"]) if cand.get("incident_id") else None,
                    "created_at": cand.get("created_at"),
                    "similarity": round(sim, 4),
                    "engine": "python_vector_cosine"
                })
        if matches:
            matches.sort(key=lambda x: x["similarity"], reverse=True)
            return matches[:limit]

    # 4. Proactive TF-IDF Cosine Similarity Fallback
    logger.info(f"[SIMILARITY ENGINE] Running deterministic TF-IDF fallback for complaint: '{target_text[:40]}...'")
    target_tokens = tokenize_and_stem(target_text)
    all_texts_tokens = [target_tokens] + [tokenize_and_stem(c.get("complaint_text", "")) for c in filtered_candidates]
    doc_count = len(all_texts_tokens)

    # Compute IDF dictionary
    doc_freq = Counter()
    for tokens in all_texts_tokens:
        for unique_term in set(tokens):
            doc_freq[unique_term] += 1

    idf_dict = {term: math.log((doc_count + 1) / (df + 1)) + 1.0 for term, df in doc_freq.items()}
    target_tfidf = compute_tfidf_vector(target_tokens, idf_dict)

    for cand in filtered_candidates:
        cand_tokens = tokenize_and_stem(cand.get("complaint_text", ""))
        cand_tfidf = compute_tfidf_vector(cand_tokens, idf_dict)
        sim = tfidf_cosine_similarity(target_tfidf, cand_tfidf)

        # Scale slight semantic bonus if identical location/ward
        if cand.get("location") and target_text and cand["location"].lower() in target_text.lower():
            sim = min(sim + 0.05, 1.0)

        matches.append({
            "id": str(cand["id"]),
            "complaint_text": cand.get("complaint_text", ""),
            "location": cand.get("location"),
            "category": cand.get("category"),
            "department": cand.get("department"),
            "priority": cand.get("priority"),
            "severity": cand.get("severity"),
            "status": cand.get("status"),
            "incident_id": str(cand["incident_id"]) if cand.get("incident_id") else None,
            "created_at": cand.get("created_at"),
            "similarity": round(sim, 4),
            "engine": "tfidf_cosine_fallback"
        })

    matches.sort(key=lambda x: x["similarity"], reverse=True)
    return matches[:limit]
