from celery_app import celery_app, startup_span, shutdown_span
from helper.config import get_settings
from sqlalchemy.exc import OperationalError
from utils.idempotency_manager import IdempotencyManager

import asyncio
import logging

logger = logging.getLogger(__name__)

@celery_app.task(
    bind=True,
    name="tasks.maintenance.clean_celery_execution_table",
    autoretry_for=(ConnectionError, TimeoutError, OperationalError),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    retry_kwargs={'max_retries': 3},
    soft_time_limit=600,
)
def clean_celery_execution_table(self):
    return asyncio.run( _clean_celery_execution_table(self))

async def _clean_celery_execution_table(task_instance):
    db_engine = vectordb_client = None
    try:
        (db_engine, db_client, llm_provider_factory, vectordb_provider_factory,
        generation_client, embedding_client,vectordb_client, template_parser) = await startup_span()

        # Create idempotency manager
        idempotency_manager = IdempotencyManager(db_client, db_engine)

        _ = await idempotency_manager.clean_old_tasks()
        return True

    except Exception as e:
        logger.error(f"Task Failed: {str(e)}")
        raise
    finally:
        try:
            if db_engine or vectordb_client:
                await shutdown_span(db_engine=db_engine, vectordb_client=vectordb_client)
        except Exception as e:
            logger.error(f"Task Failed while cleaning: {str(e)}")
