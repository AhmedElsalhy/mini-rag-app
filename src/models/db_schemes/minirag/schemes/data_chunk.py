import uuid

from datetime import datetime
from pydantic import BaseModel
from sqlalchemy import ForeignKey , DateTime, Index , func
from .minirag_base import SQLAlchemyBase
from sqlalchemy.orm import Mapped , mapped_column , relationship
from uuid import UUID as PythonUUID
from sqlalchemy.dialects.postgresql import UUID as SQLUUID , JSONB

class DataChunk(SQLAlchemyBase):

    __tablename__ = "chunks"

    chunk_id : Mapped[int] = mapped_column(
        primary_key= True,
        autoincrement= True,
    )
    chunk_uuid : Mapped[PythonUUID] = mapped_column(
        SQLUUID(as_uuid=True),
        default=uuid.uuid4,
        unique= True,
        nullable=False,
    )

    chunk_text : Mapped[str] = mapped_column(
        nullable=False
    )

    chunk_metadata : Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    chunk_order : Mapped[int] = mapped_column(
        nullable=False
    )

    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
        )

    updated_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True
          )

    chunk_project_id : Mapped[int] = mapped_column(
        ForeignKey("projects.project_id"),
        nullable=False
    )

    chunk_asset_id : Mapped[int] = mapped_column(
        ForeignKey("assets.asset_id"),
        nullable=False
    )

    project = relationship(
        "Project",
        back_populates="chunks"
    )

    asset = relationship(
        "Asset",
        back_populates="chunks"
    )

    __table_args__ = (
        Index("ix_chunk_project_id", "chunk_project_id"),
        Index("ix_chunk_asset_id", "chunk_asset_id")
    )

class RetrievedDocument(BaseModel):
    text: str
    score: float
