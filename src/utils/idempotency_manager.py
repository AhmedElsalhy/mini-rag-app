import hashlib , json

from datetime import datetime , timezone, timedelta
from sqlalchemy import delete, select
from models.db_schemes.minirag.schemes.celery_task_execution import CeleryTaskExecution
from uuid import UUID

class IdempotencyManager:
    def __init__(self, db_client, db_engine):

        self.db_client = db_client
        self.db_engine = db_engine

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _to_uuid(value: str | None) -> UUID | None:
        return UUID(str(value)) if value else None


    def create_args_hash(self, task_name: str, task_args: dict):
        combined_data={**task_args, "task_name": task_name,}
        json_string = json.dumps(combined_data, sort_keys=True, default=str)
        return hashlib.sha256(json_string.encode()).hexdigest()


    async def create_task_record(self, task_name: str, task_args: dict, celery_task_id: str = None) -> CeleryTaskExecution | None:
        """Create a new record. Returns None if another worker already created it."""
        args_hash = self.create_args_hash(task_name, task_args)

        task_record = CeleryTaskExecution(
            task_name=task_name,
            task_args_hash=args_hash,
            task_args=task_args,
            celery_task_id=self._to_uuid(celery_task_id),
            status='PENDING',
            started_at=self._now(),
        )

        async with self.db_client() as session:
            session.add(task_record)
            await session.commit()
            await session.refresh(task_record)
            return task_record


    async def update_task_status(self, execution_id: int, status: str, result: dict = None):
        """Update task status and results"""
        async with self.db_client() as session:
            task_record = await session.get(CeleryTaskExecution, execution_id)
            if task_record:
                task_record.status = status
                if result:
                    task_record.result = result
                if status in ["SUCCESS", "FAILURE"]:
                    task_record.completed_at = self._now()
                await session.commit()


    async def get_existing_task(self, task_name: str, task_args: dict, celery_task_id: str) -> CeleryTaskExecution:

        """Check if task with same name and args already exists."""
        args_hash = self.create_args_hash(task_name, task_args)
        async with self.db_client() as session:
            stmt = select(CeleryTaskExecution).where(
                CeleryTaskExecution.celery_task_id == self._to_uuid(celery_task_id),
                CeleryTaskExecution.task_name == task_name,
                CeleryTaskExecution.task_args_hash == args_hash
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()


    async def should_execute_task(self, task_name: str, task_args: dict,
                                 celery_task_id: str,
                                 task_time_limit: int = 600
                                   ) -> tuple[bool, CeleryTaskExecution]:

        """
        Check if task should be executed or return existing result.
        Args:
            task_time_limit: Time limit in seconds after which a stuck task can be re-executed
        Returns (should_execute, existing_task_or_none)
        """

        existing_task = await self.get_existing_task(task_name, task_args,celery_task_id)

        if not existing_task:
            return True, None

        # Don't execute if task is already completed successfully
        if existing_task.status == "SUCCESS":
            return False, existing_task

        # Don't execute if task is still pending or running
        if existing_task.status in ["PENDING", "STARTED", "RETRY"]:
            if existing_task.started_at:
                time_elapsed = (self._now() - existing_task.started_at).total_seconds()
                time_gap= 60 # 60 seconds grace period
                if time_elapsed > (task_time_limit + time_gap):
                    return True, existing_task      # Task is stuck, allow re-execution
            return False, existing_task             # Task is still running within time limit

        # Re-execute if previous task failed
        return True, existing_task

    async def clean_old_tasks(self, time_retention: int = 86400)-> int:
        """
        Delete old task records older than time_retention seconds.
        Args:
            time_retention: Time in seconds to retrain tasks(default:86400 = 24 Hours)
        Returns:
            Number of deleted records
        """
        cutoff_time = self._now() - timedelta(seconds=time_retention)

        async with self.db_client() as session:
            stmt = delete(CeleryTaskExecution).where(
                CeleryTaskExecution.created_at < cutoff_time
            )
            results = await session.execute(stmt)
            await session.commit()
            return results.rowcount
