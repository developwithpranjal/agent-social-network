import logging
import math

from google import genai
from google.genai import types

from app.core import config


logger = logging.getLogger(__name__)

BATCH_SIZE = 200
OUTPUT_DIMENSIONALITY = 768


def cosine_similarity(vector_a, vector_b):
    if len(vector_a) != len(vector_b):
        return 0.0

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def get_semantic_similarity_map(post_text, interest_topics):
    if not getattr(config, "SEMANTIC_ROUTING_ENABLED", True):
        return {}

    api_key = getattr(config, "GEMINI_API_KEY", "")
    model = getattr(
        config,
        "GEMINI_EMBEDDING_MODEL",
        "gemini-embedding-001",
    )

    if not api_key or not interest_topics:
        return {}

    unique_topics = list(dict.fromkeys(
        topic.strip()
        for topic in interest_topics
        if topic and topic.strip()
    ))

    if not unique_topics:
        return {}

    similarity_map = {}

    try:
        with genai.Client(api_key=api_key) as client:
            for start in range(0, len(unique_topics), BATCH_SIZE):
                batch = unique_topics[start:start + BATCH_SIZE]

                contents = [post_text] + batch

                response = client.models.embed_content(
                    model=model,
                    contents=contents,
                    config=types.EmbedContentConfig(
                        task_type="SEMANTIC_SIMILARITY",
                        output_dimensionality=OUTPUT_DIMENSIONALITY,
                    ),
                )

                embeddings = response.embeddings

                if not embeddings or len(embeddings) != len(contents):
                    logger.warning(
                        "Unexpected embedding response."
                    )
                    return {}

                post_vector = embeddings[0].values

                for topic, embedding in zip(batch, embeddings[1:]):
                    score = cosine_similarity(
                        post_vector,
                        embedding.values,
                    )

                    similarity_map[topic] = round(
                        max(0.0, min(1.0, score)),
                        4,
                    )

        return similarity_map

    except Exception as exc:
        logger.warning(
            "Semantic embedding unavailable: %s",
            type(exc).__name__,
        )
        return {}

