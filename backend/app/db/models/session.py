from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Column, DateTime, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class Session(Base):
    __tablename__ = "sessions"

    id: uuid.UUID = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_prompt: str = Column(Text, nullable=False)
    status: str = Column(
        String(50),
        default="pending",
        index=True,
        nullable=False,
    )
    problem_understanding: Optional[dict[str, Any]] = Column(JSONB, nullable=True)
    task_decomposition: Optional[dict[str, Any]] = Column(JSONB, nullable=True)
    iteration_count: int = Column(Integer, default=0, nullable=False)
    max_iterations: int = Column(Integer, default=3, nullable=False)
    agent_ids: list[str] = Column(JSONB, default=list, nullable=False)
    config: dict[str, Any] = Column(JSONB, default=dict, nullable=False)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        index=True,
        nullable=False,
    )
    updated_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    completed_at: Optional[datetime] = Column(DateTime, nullable=True)
    metadata: dict[str, Any] = Column(JSONB, default=dict, nullable=False)

    # ── Relationships ────────────────────────────────────────────────────────
    ideas = relationship("Idea", back_populates="session", cascade="all, delete-orphan")
    clusters = relationship("Cluster", back_populates="session", cascade="all, delete-orphan")
    discussions = relationship("Discussion", back_populates="session", cascade="all, delete-orphan")
    fusions = relationship("Fusion", back_populates="session", cascade="all, delete-orphan")
    cross_reviews = relationship("CrossReview", back_populates="session", cascade="all, delete-orphan")
    final_output = relationship("FinalOutput", back_populates="session", uselist=False, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Session(id={self.id}, status='{self.status}')>"
