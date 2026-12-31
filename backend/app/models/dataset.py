"""Dataset metadata model.

Files themselves live on disk (uploaded raw copy + parquet working copies);
the database stores only metadata, ownership and storage paths.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class Dataset(Base, TimestampMixin):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(512), default="")
    file_type: Mapped[str] = mapped_column(String(16), default="csv")  # csv / xlsx / xls

    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    column_count: Mapped[int] = mapped_column(Integer, default=0)

    # lifecycle: uploaded -> profiled -> cleaned (stages tracked via activity log)
    status: Mapped[str] = mapped_column(String(32), default="uploaded")

    # storage paths (relative to settings.storage_path)
    raw_path: Mapped[str] = mapped_column(String(1024), default="")
    current_path: Mapped[str] = mapped_column(String(1024), default="")
    profile_json: Mapped[str] = mapped_column(Text, default="")

    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str] = mapped_column(Text, default="")

    owner: Mapped["User"] = relationship(back_populates="datasets")
