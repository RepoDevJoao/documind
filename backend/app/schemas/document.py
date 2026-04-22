from pydantic import BaseModel
import uuid
from datetime import datetime
from app.db.models.document import DocumentStatus


class DocumentListResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_size: int
    status: DocumentStatus
    page_count: int | None
    chunk_count: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentResponse(DocumentListResponse):
    summary: str | None
    error_message: str | None
    updated_at: datetime