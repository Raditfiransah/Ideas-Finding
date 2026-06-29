from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship

from app.db.base import Base


class Idea(Base):
    __tablename__ = "ideas"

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
    agent_type: str = Column(String(100), nullable=False, index=True)
    title: str = Column(String(500), nullable=False)
    summary: str = Column(Text, nullable=False)
    reasoning: str = Column(Text, nullable=True)
    advantages: list[str] = Column(JSONB, default=list, nullable=False)
    disadvantages: list[str] = Column(JSONB, default=list, nullable=False)
    risks: list[dict[str, Any]] = Column(JSONB, default=list, nullable=False)
    assumptions: list[str] = Column(JSONB, default=list, nullable=False)
    required_resources: list[str] = Column(JSONB, default=list, nullable=False)
    confidence: float = Column(Float, default=0.0, nullable=False)
    evidence: list[dict[str, Any]] = Column(JSONB, default=list, nullable=False)
    references: list[str] = Column(JSONB, default=list, nullable=False)
    category: str = Column(String(100), nullable=True)
    status: str = Column(String(50), default="active", nullable=False, index=True)
    normalized: bool = Column(default=False, nullable=False)
    embedding: Optional[list[float]] = Column(ARRAY(Float), nullable=True)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    session = relationship("Session", back_populates="ideas")

    def __repr__(self) -> str:
        return f"<Idea(id={self.id}, title='{self.title[:50]}', agent='{self.agent_type}')>"
