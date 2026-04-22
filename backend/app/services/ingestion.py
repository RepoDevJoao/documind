import uuid
from pathlib import Path

import fitz  # PyMuPDF
from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.db.models.document import Document, DocumentStatus
from app.db.models.chunk import Chunk

logger = get_logger(__name__)
client = OpenAI(api_key=settings.openai_api_key)


def extract_text_from_pdf(file_path: str) -> list[dict]:
    """
    Extracts text per page from a PDF file.
    Returns a list of {page_number, text} dicts.
    """
    pages = []
    doc = fitz.open(file_path)

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        if text:
            pages.append({"page_number": page_num, "text": text})

    doc.close()
    logger.info("pdf_extracted", file_path=file_path, pages=len(pages))
    return pages


def chunk_pages(pages: list[dict]) -> list[dict]:
    """
    Splits pages into overlapping chunks of ~chunk_size tokens.
    Preserves page_number for source attribution.
    """
    chunks = []
    chunk_size = settings.chunk_size
    overlap = settings.chunk_overlap
    index = 0

    for page in pages:
        words = page["text"].split()
        start = 0

        while start < len(words):
            end = start + chunk_size
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)

            if len(chunk_text.strip()) > 50:  # skip tiny fragments
                chunks.append({
                    "content": chunk_text,
                    "chunk_index": index,
                    "page_number": page["page_number"],
                    "token_count": len(chunk_words),
                })
                index += 1

            if end >= len(words):
                break
            start += chunk_size - overlap

    logger.info("chunks_created", total_chunks=len(chunks))
    return chunks


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Calls OpenAI embeddings API in batches of 100.
    Returns a list of embedding vectors.
    """
    embeddings = []
    batch_size = 100

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        response = client.embeddings.create(
            model=settings.embedding_model,
            input=batch,
        )
        embeddings.extend([item.embedding for item in response.data])
        logger.info("embeddings_generated", batch=i // batch_size + 1, count=len(batch))

    return embeddings


def ingest_document(db: Session, document_id: str) -> None:
    """
    Full ingestion pipeline:
    1. Load document from DB
    2. Extract text from PDF
    3. Chunk text with overlap
    4. Generate embeddings
    5. Save chunks to DB
    6. Update document status
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise ValueError(f"Document {document_id} not found")

    # Mark as processing
    document.status = DocumentStatus.PROCESSING
    db.commit()

    try:
        # Step 1: Extract text
        pages = extract_text_from_pdf(document.file_path)
        if not pages:
            raise ValueError("No text could be extracted from this PDF")

        # Step 2: Chunk
        raw_chunks = chunk_pages(pages)
        if not raw_chunks:
            raise ValueError("Document produced no valid chunks")

        # Step 3: Generate embeddings
        texts = [c["content"] for c in raw_chunks]
        embeddings = generate_embeddings(texts)

        # Step 4: Save chunks to DB
        chunk_objects = [
            Chunk(
                document_id=document.id,
                content=chunk["content"],
                chunk_index=chunk["chunk_index"],
                page_number=chunk["page_number"],
                token_count=chunk["token_count"],
                embedding=embedding,
            )
            for chunk, embedding in zip(raw_chunks, embeddings)
        ]
        db.bulk_save_objects(chunk_objects)

        # Step 5: Update document metadata
        document.page_count = max(p["page_number"] for p in pages)
        document.chunk_count = len(raw_chunks)
        document.status = DocumentStatus.READY
        db.commit()

        logger.info(
            "ingestion_complete",
            document_id=document_id,
            pages=document.page_count,
            chunks=document.chunk_count,
        )

    except Exception as exc:
        document.status = DocumentStatus.ERROR
        document.error_message = str(exc)
        db.commit()
        logger.error("ingestion_error", document_id=document_id, error=str(exc))
        raise