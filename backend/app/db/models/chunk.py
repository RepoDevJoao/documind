import uuid

from sqlalchemy import Column, Integer, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.core.config import settings
from app.db.base import Base, TimestampMixin


class Chunk(Base, TimestampMixin):
    __tablename__ = "chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)

    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)  # order within the document
    page_number = Column(Integer, nullable=True)
    token_count = Column(Integer, nullable=True)

    embedding = Column(Vector(settings.embedding_dimensions), nullable=True)

    document = relationship("Document", back_populates="chunks")

    __table_args__ = (
        # IVFFlat index for fast approximate nearest neighbor search
        Index(
            "ix_chunks_embedding",
            embedding,
            postgresql_using="ivfflat",
            postgresql_with={"lists": 100},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    def __repr__(self) -> str:
        return f"<Chunk id={self.id} document_id={self.document_id} index={self.chunk_index}>"