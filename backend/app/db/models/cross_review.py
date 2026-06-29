from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class CrossReview(Base):
    __tablename__ = "cross_reviews"

    id: uuid.UUID = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: uuid.UUID = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewer: str = Column(String(100), nullable=False, index=True)
    target_idea_id: uuid.UUID = Column(
        UUID(as_uuid=True),
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weaknesses: list[Any] = Column(JSONB, default=list, nullable=False)
    fusion_opportunities: list[Any] = Column(JSONB, default=list, nullable=False)
    inconsistencies: list[Any] = Column(JSONB, default=list, nullable=False)
    improvements: list[Any] = Column(JSONB, default=list, nullable=False)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    session = relationship("Session", back_populates="cross_reviews")

    def __repr__(self) -> str:
        return f"<CrossReview(id={self.id}, reviewer='{self.reviewer}')>"
