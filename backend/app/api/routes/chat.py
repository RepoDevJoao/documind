import uuid
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, DBSession
from app.core.logging import get_logger
from app.db.models.document import Document, DocumentStatus
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.retrieval import retrieve_context
from app.services.llm import stream_chat_response

logger = get_logger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/{document_id}")
async def chat_with_document(
    document_id: uuid.UUID,
    payload: ChatRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id,
    ).first()

    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if document.status != DocumentStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document is not ready. Current status: {document.status}",
        )

    logger.info(
        "chat_request",
        document_id=str(document_id),
        user_id=str(current_user.id),
        question_length=len(payload.question),
    )

    # Retrieve relevant chunks
    context_chunks = retrieve_context(db=db, document_id=document_id, question=payload.question)

    if not context_chunks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relevant content found for this question",
        )

    # Stream the response
    return StreamingResponse(
        stream_chat_response(
            question=payload.question,
            context_chunks=context_chunks,
            document_filename=document.original_filename,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )