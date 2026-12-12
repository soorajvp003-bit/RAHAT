import logging
import os
from typing import List, Optional
from app.core.config import settings

logger = logging.getLogger("civicai.embeddings")

# gemini-embedding-001 supports Matryoshka truncation via output_dimensionality.
# We use 768 dims to stay within pgvector HNSW index limit (max 2000) and
# keep compatibility with the complaints.embedding vector(768) column.
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768


def generate_gemini_embedding(text: str) -> Optional[List[float]]:
    """
    Generates a 768-dimensional text embedding using gemini-embedding-001
    with Matryoshka truncation (output_dimensionality=768).
    Returns None if key is missing or call fails (triggers TF-IDF fallback in similarity_service).
    """
    api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key.startswith("your-"):
        logger.info("GEMINI_API_KEY is not configured; Gemini embedding unavailable.")
        return None

    cleaned_text = text.strip()
    if not cleaned_text:
        return None

    # Try official google-genai SDK
    try:
        from google import genai
        from google.genai import types as genai_types
        client = genai.Client(api_key=api_key)
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=cleaned_text,
            config=genai_types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIM)
        )
        if response.embeddings and len(response.embeddings) > 0:
            vals = response.embeddings[0].values
            if vals:
                return list(vals)
    except Exception as e1:
        logger.warning(f"google-genai {EMBEDDING_MODEL} embed_content (dim={EMBEDDING_DIM}) failed: {e1}")
        # Try without output_dimensionality config (some SDK versions differ)
        try:
            from google import genai as genai2
            client2 = genai2.Client(api_key=api_key)
            response2 = client2.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=cleaned_text,
            )
            if response2.embeddings and len(response2.embeddings) > 0:
                vals = response2.embeddings[0].values
                if vals:
                    # Truncate to 768 if longer
                    return list(vals)[:EMBEDDING_DIM]
        except Exception as e1b:
            logger.warning(f"google-genai fallback embed also failed: {e1b}")

    # Try google-generativeai legacy SDK
    try:
        import google.generativeai as genai_legacy
        genai_legacy.configure(api_key=api_key)
        result = genai_legacy.embed_content(
            model=f"models/{EMBEDDING_MODEL}",
            content=cleaned_text,
            task_type="clustering",
            output_dimensionality=EMBEDDING_DIM
        )
        if "embedding" in result:
            return list(result["embedding"])[:EMBEDDING_DIM]
    except Exception as e2:
        logger.error(f"google-generativeai embed_content failed: {e2}")

    logger.warning("All embedding attempts failed. Returning None — TF-IDF fallback will be used.")
    return None
