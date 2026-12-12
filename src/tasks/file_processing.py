import logging
import asyncio
from celery_app import celery_app, shutdown_span, startup_span
from controllers import  ProcessController, NLPController
from helper.config import get_settings
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.db_schemes import DataChunk
from models.Asset_model import AssetModel
from models.enums.AssetTypeEnum import AssetTypeEnum
from models import ResponseSignal
from sqlalchemy.exc import OperationalError
from utils.idempotency_manager import IdempotencyManager

logger = logging.getLogger(__name__)

@celery_app.task(
        bind=True,
        name= "tasks.file_processing.process_project_files",
        autoretry_for=(ConnectionError, TimeoutError, OperationalError),
        retry_backoff=True,
        retry_backoff_max=300,
        retry_jitter=True,
        retry_kwargs={'max_retries': 3},
        soft_time_limit=600,
                 )
def process_project_files(self, project_id: int, file_id: int, chunk_size: int, overlap_size: int, do_reset: int ):

    return asyncio.run(
        _process_project_files(self, project_id= project_id, file_id=file_id, chunk_size=chunk_size,
                               overlap_size=overlap_size, do_reset=do_reset
                               )
    )


async def _process_project_files(task_instance, project_id: int , file_id: int, chunk_size: int, overlap_size: int, do_reset: int):

    db_engine = vectordb_client = None
    try:

        (db_engine, db_client, llm_provider_factory, vectordb_provider_factory,
        generation_client, embedding_client,vectordb_client, template_parser) = await startup_span()

        # Create idempotency manager
        idempotency_manager = IdempotencyManager(db_client, db_engine)

        # Define task arguments for idempotency check
        task_args={
            "project_id":project_id,
            "file_id":file_id,
            "chunk_size": chunk_size,
            "overlap_size": overlap_size,
            "do_reset": do_reset,
        }

        task_name = "tasks.file_processing.process_project_files"
        settings = get_settings()

        #Check if task should execute (600 s = 10 minute timeout)
        should_execute, existing_task = await idempotency_manager.should_execute_task(
            task_name=task_name,
            task_args=task_args,
            celery_task_id=task_instance.request.id,
            task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
        )

        if not should_execute:
            logger.warning(f"Can not handle the task | Status: {existing_task.status}")
            return existing_task.result

        if existing_task:
            # Update existing task with new celery task ID
            await idempotency_manager.update_task_status(
                execution_id=existing_task.execution_id,
                status="PENDING"
            )
            task_record = existing_task
        else:
            # Create new task record
            task_record = await idempotency_manager.create_task_record(
                task_name=task_name,
                task_args=task_args,
                celery_task_id=task_instance.request.id
            )
        # Update status to STARTED
        await idempotency_manager.update_task_status(
            execution_id=task_record.execution_id,
            status="STARTED"
        )

        project_model =await ProjectModel.create_instance(db_client=db_client)
        project = await project_model.get_project_or_create_one(project_id=project_id)

        asset_model= await AssetModel.create_instance(db_client = db_client)

        # Which files to process: one file, or all files of the project
        if file_id:
            asset_record = await asset_model.get_asset_record(
                asset_project_id=project.project_id,
                asset_name=file_id
            )
            if asset_record is None:
                # Update task status to FAILURE
                await idempotency_manager.update_task_status(
                    execution_id=task_record.execution_id,
                    status="FAILURE",
                    result={"signal":ResponseSignal.FILE_ID_ERROR.value}
                )
                raise ValueError(f"{ResponseSignal.FILE_ID_ERROR.value}: no asset for file {file_id}")

            project_files_ids={asset_record.asset_id : asset_record.asset_name}

        else:
            project_files = await asset_model.get_all_project_assets(
            asset_project_id=project.project_id,
            asset_type=AssetTypeEnum.FILE.value
            )
            project_files_ids={
                record.asset_id : record.asset_name
                for record in project_files
            }

        if not project_files_ids:
            # Update task status to FAILURE
            await idempotency_manager.update_task_status(
                execution_id=task_record.execution_id,
                status="FAILURE",
                result={"signal":ResponseSignal.NO_FILES_ERROR.value}
            )
            raise ValueError(f"{ResponseSignal.NO_FILES_ERROR.value}: no files for project {project.project_id}")

        process_controller = ProcessController(project_id= project_id)
        chunk_model =await ChunkModel.create_instance(db_client=db_client)

        if do_reset == 1:

            nlp_controller = NLPController(
                vectordb_client=vectordb_client,
                generation_client=generation_client,
                embedding_client=embedding_client,
                template_parser=template_parser
            )

            # delete associated vectors collection
            collection_name = nlp_controller.create_collection_name(project_id=project.project_id)
            _ = await vectordb_client.delete_collection(collection_name)

            # delete associated chunks
            _ = await chunk_model.delete_chunk_by_project_id(project_id=project.project_id)

        inserted_chunks = 0
        processed_files = 0
        total_files = len(project_files_ids)

        for asset_id, file_id in project_files_ids.items():
            file_content = process_controller.get_file_content(file_id= file_id)
            if file_content is None:
                logger.error(f"Error while reading file: {file_id}")
                continue

            file_chunks = process_controller.process_file_content(
                file_content = file_content,
                file_id = file_id,
                chunk_size = chunk_size,
                overlap_size = overlap_size
                )

            if not file_chunks:
                logger.error(f"No Chunks for file: {file_id}")
                continue

            file_chunks_records = [
                DataChunk(
                    chunk_text=chunk.page_content,
                    chunk_metadata=chunk.metadata,
                    chunk_order=i +1,
                    chunk_project_id=project.project_id,
                    chunk_asset_id=asset_id
                )
                for i,chunk in enumerate( file_chunks )
            ]

            inserted_chunks += await chunk_model.insert_many_chunks(chunks= file_chunks_records)
            processed_files += 1

            # Progress for the status endpoint
            task_instance.update_state(
                state="PROGRESS",
                meta={"Processed_files": processed_files, "total_files": total_files}
            )

            await idempotency_manager.update_task_status(
                execution_id=task_record.execution_id,
                status="SUCCESS",
                result={"signal":ResponseSignal.PROCESSING_SUCCESS.value}
            )

        return {
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunks": inserted_chunks,
            "processed_files": processed_files,
            "project_id": project_id,
            "do_reset": do_reset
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
