import uuid

from uuid import UUID as PythonUUID
from sqlalchemy import DateTime, func
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID as SQLUUID
from .minirag_base import SQLAlchemyBase
from sqlalchemy.orm import Mapped , mapped_column , relationship

class Project(SQLAlchemyBase):

    __tablename__ = "projects"

    project_id : Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
        )

    project_uuid : Mapped[PythonUUID] = mapped_column(
        SQLUUID(as_uuid=True),
        default=uuid.uuid4,
        unique=True,
        nullable=False,
        )

    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
        )

    updated_at : Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True
          )

    assets = relationship("Asset", back_populates="project")
    chunks = relationship("DataChunk", back_populates="project")
