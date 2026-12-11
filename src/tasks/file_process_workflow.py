from celery import chain
from celery_app import celery_app
import asyncio
from tasks.file_processing import process_project_files
from tasks.data_indexing import _index_data_content
from sqlalchemy.exc import OperationalError

import logging

logger = logging.getLogger(__name__)

@celery_app.task(
        bind=True,
        name= "tasks.file_process_workflow.push_after_process_task",
        autoretry_for=(ConnectionError, TimeoutError, OperationalError),
        retry_backoff=True,
        retry_backoff_max=300,
        retry_jitter=True,
        retry_kwargs={'max_retries': 3},
        soft_time_limit=600,
)
def push_after_process_task(self, prev_task_result):

    # prev_task_result = what process_project_files returned
    project_id = prev_task_result.get("project_id")
    do_reset = prev_task_result.get("do_reset")

    task_result = asyncio.run(
        _index_data_content(self, project_id, do_reset)
    )

    return {
        "project_id": project_id,
        "do_reset":do_reset,
        "task_result":task_result
    }


@celery_app.task(
        bind=True,
        name= "tasks.file_process_workflow.process_and_push_workflow",
                 )
def process_and_push_workflow( self, project_id: int,
                               file_id: int, chunk_size: int,
                               overlap_size: int, do_reset: int
                              ):
    workflow = chain(
        process_project_files.s(project_id, file_id, chunk_size, overlap_size, do_reset ),
        push_after_process_task.s()
    )

    result = workflow.apply_async()

    return {
        "signal": "WORKFLOW_STARTED",
        "workflow_id": result.id,
        "tasks": ["process_project_files", "index_data_content"],
    }
