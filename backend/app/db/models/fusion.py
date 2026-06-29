from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class Fusion(Base):
    __tablename__ = "fusions"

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
    title: str = Column(String(500), nullable=False)
    description: str = Column(Text, nullable=True)
    source_idea_ids: list[Any] = Column(JSONB, default=list, nullable=False)
    how_combined: str = Column(Text, nullable=True)
    strengths: list[str] = Column(JSONB, default=list, nullable=False)
    weaknesses: list[str] = Column(JSONB, default=list, nullable=False)
    confidence: float = Column(Float, default=0.0, nullable=False)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    session = relationship("Session", back_populates="fusions")

    def __repr__(self) -> str:
        return f"<Fusion(id={self.id}, title='{self.title[:50]}')>"
