from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class Discussion(Base):
    __tablename__ = "discussions"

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
    round_number: int = Column(Integer, nullable=False, index=True)
    agent_id: str = Column(String(100), nullable=False, index=True)
    target_idea_id: Optional[uuid.UUID] = Column(
        UUID(as_uuid=True),
        ForeignKey("ideas.id", ondelete="SET NULL"),
        nullable=True,
    )
    content: str = Column(Text, nullable=False)
    post_type: str = Column(String(50), nullable=False, default="comment")
    votes: int = Column(Integer, default=0, nullable=False)
    references: list[Any] = Column(JSONB, default=list, nullable=False)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    session = relationship("Session", back_populates="discussions")

    def __repr__(self) -> str:
        return f"<Discussion(id={self.id}, round={self.round_number}, agent='{self.agent_id}')>"
