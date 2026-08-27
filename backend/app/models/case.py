"""Customer review case model."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.document import Document


class Case(Base):
    """Case model representing a single investigator workflow case."""

    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
        default="",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="open",  # "open", "completed"
    )
    classification: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default=None,  # "A" (Compliant), "B" (Avoidance), "C" (Investigation), "D" (Insufficient)
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,  # 0.0 to 100.0
    )
    created_by: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # ─── Relationships ───
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="case",
        cascade="all, delete-orphan",
    )
    def __repr__(self) -> str:
        """Return a string representation of the case."""
        return f"<Case {self.name} - Status: {self.status} (Risk: {self.classification})>"
