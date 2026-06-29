from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Float, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db.base import Base


class FinalOutput(Base):
    __tablename__ = "final_outputs"

    id: uuid.UUID = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: uuid.UUID = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    executive_summary: str = Column(Text, nullable=True)
    selected_solution: dict[str, Any] = Column(JSONB, nullable=True)
    reason: str = Column(Text, nullable=True)
    tradeoffs: list[Any] = Column(JSONB, default=list, nullable=False)
    implementation_plan: list[Any] = Column(JSONB, default=list, nullable=False)
    potential_risks: list[Any] = Column(JSONB, default=list, nullable=False)
    confidence: float = Column(Float, default=0.0, nullable=False)
    alternative_solutions: list[Any] = Column(JSONB, default=list, nullable=False)
    deliberation_metadata: dict[str, Any] = Column(JSONB, nullable=True)
    created_at: datetime = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    session = relationship("Session", back_populates="final_output")

    def __repr__(self) -> str:
        return f"<FinalOutput(id={self.id}, session_id={self.session_id})>"
