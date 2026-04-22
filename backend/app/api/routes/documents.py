import os
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DBSession
from app.core.config import settings
from app.core.logging import get_logger
from app.db.models.document import Document, DocumentStatus
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.workers.tasks import process_document_task

logger = get_logger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_MIME_TYPES = {"application/pdf"}
MAX_SIZE_BYTES = settings.max_upload_size_mb * 1024 * 1024


@router.get("/", response_model=list[DocumentListResponse])
def list_documents(current_user: CurrentUser, db: DBSession):
    documents = (
        db.query(Document)
        .filter(Document.owner_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return documents


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: uuid.UUID, current_user: CurrentUser, db: DBSession):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id,
    ).first()

    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    return document


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    current_user: CurrentUser,
    db: DBSession,
    file: UploadFile = File(...),
):
    # Validate mime type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Accepted: PDF",
        )

    # Read and validate size
    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb}MB",
        )

    # Save file to disk
    upload_dir = Path(settings.upload_dir) / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4()}.pdf"
    file_path = upload_dir / stored_filename

    with open(file_path, "wb") as f:
        f.write(content)

    logger.info("file_uploaded", user_id=str(current_user.id), filename=file.filename, size=len(content))

    # Create document record
    document = Document(
        owner_id=current_user.id,
        filename=stored_filename,
        original_filename=file.filename,
        file_path=str(file_path),
        file_size=len(content),
        mime_type=file.content_type,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Dispatch background task
    process_document_task.delay(str(document.id))

    logger.info("ingestion_queued", document_id=str(document.id))

    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: uuid.UUID, current_user: CurrentUser, db: DBSession):
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id,
    ).first()

    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Remove file from disk
    try:
        os.remove(document.file_path)
    except FileNotFoundError:
        logger.warning("file_not_found_on_delete", file_path=document.file_path)

    db.delete(document)
    db.commit()