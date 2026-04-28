"""SQLAlchemy ORM models for the Fashion application."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, declarative_base, mapped_column, relationship

Base = declarative_base()


class Garment(Base):
    """Garment model - represents an uploaded and classified fashion image."""

    __tablename__ = "garments"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # File Information
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_path: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)

    # AI-Generated Classification Attributes
    garment_type: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    style: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    material: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    color: Mapped[Optional[str]] = mapped_column(String(100), index=True, default=None)
    color_palette: Mapped[Optional[str]] = mapped_column(String(100), index=True, nullable=True)
    pattern: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    season: Mapped[Optional[str]] = mapped_column(String(50), index=True, default=None)
    occasion: Mapped[Optional[str]] = mapped_column(String(100), index=True, default=None)
    consumer_profile: Mapped[Optional[str]] = mapped_column(String(255), default=None)
    trend_notes: Mapped[Optional[str]] = mapped_column(Text, default=None)
    location_context: Mapped[Optional[str]] = mapped_column(String(255), default=None)

    # Full Description
    description: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Raw JSON Response from AI Model
    raw_json: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    is_deleted: Mapped[int] = mapped_column(Integer, default=0)  # Soft delete

    # Relationships
    annotations: Mapped[list["Annotation"]] = relationship(
        "Annotation",
        back_populates="garment",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    # Indexes for common queries
    __table_args__ = (
        Index("idx_garments_created_at", "created_at"),
        Index("idx_garments_color_season", "color", "season"),
        Index("idx_garments_garment_type", "garment_type"),
        Index("idx_garments_style", "style"),
    )

    def __repr__(self) -> str:
        return f"<Garment(id={self.id}, type={self.garment_type}, color={self.color})>"


class Annotation(Base):
    """Annotation model - user-added tags and notes for a garment."""

    __tablename__ = "annotations"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Foreign Key
    garment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("garments.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # User-Generated Content
    tags: Mapped[Optional[str]] = mapped_column(String(512), default=None)
    notes: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relationships
    garment: Mapped[Optional[Garment]] = relationship(
        "Garment",
        back_populates="annotations"
    )

    __table_args__ = (
        Index("idx_annotations_garment_id", "garment_id"),
    )

    def __repr__(self) -> str:
        return f"<Annotation(id={self.id}, garment_id={self.garment_id})>"
