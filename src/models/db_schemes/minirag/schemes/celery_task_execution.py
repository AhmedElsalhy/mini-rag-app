
from uuid import UUID as PythonUUID
from sqlalchemy import DateTime, Index, func
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID as SQLUUID , JSONB
from .minirag_base import SQLAlchemyBase
from sqlalchemy.orm import Mapped , mapped_column

class CeleryTaskExecution(SQLAlchemyBase):

    __tablename__ = "celery_task_executions"

    execution_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    task_name: Mapped[str] = mapped_column(
        nullable=False
    )

    task_args_hash: Mapped[str] = mapped_column(             # SHA-256 hash of task arguments
        nullable=False,
    )

    celery_task_id: Mapped[PythonUUID | None] = mapped_column(
        SQLUUID(as_uuid=True),
        nullable=True,
        unique=True,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        nullable=False,
        default="PENDING",
    )

    task_args: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    result: Mapped[dict | None] = mapped_column(
    JSONB,
    nullable=True,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
        )

    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True
          )


    __table_args__=(
        Index('ixc_task_name_args_hash_celery', task_name,task_args_hash,celery_task_id,unique=True),
        Index('ixc_task_execution_status', status),
        Index('ixc_task_execution_created_at', created_at),
    )
