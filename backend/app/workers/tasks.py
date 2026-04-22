from celery import Celery
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

celery_app = Celery(
    "documind",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def process_document_task(self, document_id: str):
    """
    Background task: extract text from PDF, chunk it, generate embeddings, save to DB.
    Retries up to 3 times with 30s delay on failure.
    """
    from app.db.session import SessionLocal
    from app.db.models.user import User
    from app.db.models.document import Document
    from app.db.models.chunk import Chunk
    from app.services.ingestion import ingest_document

    logger.info("task_started", document_id=document_id, task_id=self.request.id)

    db = SessionLocal()
    try:
        ingest_document(db=db, document_id=document_id)
        logger.info("task_completed", document_id=document_id)
    except Exception as exc:
        logger.error("task_failed", document_id=document_id, error=str(exc))
        db.close()
        raise self.retry(exc=exc)
    finally:
        db.close()