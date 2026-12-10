import asyncio
import logging
from celery_app import celery_app, shutdown_span, startup_span
from sqlalchemy.exc import OperationalError
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from controllers import NLPController
from models import ResponseSignal
from tqdm.auto import tqdm

logger = logging.getLogger(__name__)

@celery_app.task(
    bind=True,
    name= "tasks.data_indexing.index_data_content",
    autoretry_for=(ConnectionError, TimeoutError, OperationalError),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    retry_kwargs={'max_retries': 3},
    soft_time_limit=600,
)
def index_data_content(self, project_id: int , do_reset: int):
    return asyncio.run(
        _index_data_content(self, project_id= project_id, do_reset= do_reset)
    )


async def _index_data_content(task_instance, project_id: int, do_reset: int):

    db_engine = vectordb_client = None
    try:
        (db_engine, db_client, llm_provider_factory, vectordb_provider_factory,
        generation_client, embedding_client,vectordb_client, template_parser) = await startup_span()

        project_model = await ProjectModel.create_instance(
                db_client=db_client
            )

        chunk_model = await ChunkModel.create_instance(
            db_client=db_client
        )

        project = await project_model.get_project_or_create_one(
            project_id=project_id
        )

        if not project:
            raise ValueError(f"{ResponseSignal.PROJECT_NOT_FOUND_ERROR.value}: {project_id}")

        nlp_controller = NLPController(
            vectordb_client=vectordb_client,
            generation_client=generation_client,
            embedding_client=embedding_client,
            template_parser=template_parser
        )


        # create collection if not exists
        collection_name = nlp_controller.create_collection_name(project_id=project.project_id)

        _ = await vectordb_client.create_collection(
            collection_name = collection_name,
            embedding_size = embedding_client.embedding_size,
            do_reset = do_reset
        )

        # setup batching
        total_chunks_count = await chunk_model.get_total_chunks_count(project_id=project.project_id)
        pbar = tqdm(total=total_chunks_count, desc="Vector Indexing",position=0)

        page_no = 1
        inserted_items_count = 0

        while True:
            page_chunks = await chunk_model.get_project_chunks(project_id=project.project_id, page_no=page_no)
            if not page_chunks:
                break
            page_no += 1

            is_inserted = await nlp_controller.index_into_vector_db(
                project=project,
                chunks=page_chunks,
                chunks_ids=[c.chunk_id for c in page_chunks],
            )

            if not is_inserted:
                raise RuntimeError(ResponseSignal.INSERT_INTO_VECTORDB_ERROR.value)

            inserted_items_count += len(page_chunks)
            pbar.update(len(page_chunks))

            task_instance.update_state(
                state="PROGRESS",
                meta={"indexed_chunks": inserted_items_count, "total_chunks": total_chunks_count},
            )

        return {
            "signal": ResponseSignal.INSERT_INTO_VECTORDB_SUCCESS.value,
            "inserted_items_count": inserted_items_count,
        }

    except Exception as e:
        logger.error(f"Task Failed: {str(e)}")
        raise
    finally:
        try:
            if db_engine or vectordb_client:
                await shutdown_span(db_engine=db_engine, vectordb_client=vectordb_client)
        except Exception as e:
            logger.error(f"Task Failed while cleaning: {str(e)}")
