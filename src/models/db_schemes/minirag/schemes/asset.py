import uuid
from datetime import datetime
from .minirag_base import SQLAlchemyBase
from uuid import UUID as PythonUUID
from sqlalchemy import  ForeignKey , Index , DateTime , func
from sqlalchemy.dialects.postgresql import UUID as SQLUUID , JSONB
from sqlalchemy.orm import Mapped , mapped_column , relationship

class Asset(SQLAlchemyBase):

    __tablename__ = "assets"

    asset_id : Mapped[int] = mapped_column(
            primary_key=True,
            autoincrement=True
            )

    asset_uuid : Mapped[PythonUUID] = mapped_column(
            SQLUUID(as_uuid=True),
            default=uuid.uuid4,
            unique=True,
            nullable=False,
            )

    asset_type : Mapped[str] = mapped_column(
        nullable=False
    )

    asset_name : Mapped[str] = mapped_column(
        nullable=False
    )
    asset_size : Mapped[int] = mapped_column(
        nullable=False
    )

    asset_config : Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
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

    asset_project_id : Mapped[int] = mapped_column(
        ForeignKey("projects.project_id"),
        nullable=False
    )

    project = relationship("Project", back_populates="assets")

    chunks = relationship("DataChunk", back_populates="asset")

    __table_args__ =(
        Index("ix_asset_project_id", "asset_project_id"),
    )
