from typing import AsyncGenerator
from openai import OpenAI

from app.core.config import settings
from app.core.logging import get_logger
from app.db.models.chunk import Chunk

logger = get_logger(__name__)
client = OpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are DocuMind, an expert document analyst.
Your job is to answer questions about a document based exclusively on the provided context.

Rules:
- Answer only based on the provided context. Never use outside knowledge.
- If the answer is not in the context, say so clearly.
- Be concise and precise.
- Cite the page number(s) when relevant (e.g., "According to page 3...").
- Use markdown formatting for clarity when appropriate.
"""


def build_context_prompt(chunks: list[Chunk], document_filename: str) -> str:
    context_parts = []
    for chunk in chunks:
        page_info = f"[Page {chunk.page_number}]" if chunk.page_number else "[Unknown page]"
        context_parts.append(f"{page_info}\n{chunk.content}")

    context = "\n\n---\n\n".join(context_parts)
    return f"Document: {document_filename}\n\n{context}"


async def stream_chat_response(
    question: str,
    context_chunks: list[Chunk],
    document_filename: str,
) -> AsyncGenerator[str, None]:
    """
    Streams GPT response as Server-Sent Events (SSE).
    Each chunk is yielded as: data: <text>\n\n
    """
    context = build_context_prompt(context_chunks, document_filename)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ]

    logger.info("llm_stream_start", model=settings.chat_model, question_length=len(question))

    try:
        stream = client.chat.completions.create(
            model=settings.chat_model,
            messages=messages,
            stream=True,
            temperature=0.2,  # low temp for factual accuracy
            max_tokens=1500,
        )

        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield f"data: {delta.content}\n\n"

        yield "data: [DONE]\n\n"
        logger.info("llm_stream_complete")

    except Exception as exc:
        logger.error("llm_stream_error", error=str(exc))
        yield f"data: [ERROR] {str(exc)}\n\n"