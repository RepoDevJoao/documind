import uuid
from sqlalchemy.orm import Session
from openai import OpenAI

from app.core.config import settings
from app.core.logging import get_logger
from app.db.models.chunk import Chunk

logger = get_logger(__name__)
client = OpenAI(api_key=settings.openai_api_key)


def embed_query(question: str) -> list[float]:
    """Generates embedding vector for the user's question."""
    response = client.embeddings.create(
        model=settings.embedding_model,
        input=question,
    )
    return response.data[0].embedding


def retrieve_context(
    db: Session,
    document_id: uuid.UUID,
    question: str,
    top_k: int | None = None,
) -> list[Chunk]:
    """
    Embeds the question and retrieves the top-k most semantically similar
    chunks from the document using pgvector cosine similarity.
    """
    top_k = top_k or settings.retrieval_top_k
    query_embedding = embed_query(question)

    chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id)
        .order_by(Chunk.embedding.cosine_distance(query_embedding))
        .limit(top_k)
        .all()
    )

    logger.info(
        "context_retrieved",
        document_id=str(document_id),
        chunks_found=len(chunks),
        top_k=top_k,
    )

    return chunks