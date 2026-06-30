from sqlalchemy import Column, String, Text, Integer, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base
import uuid
from datetime import datetime

class SessionModel(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_prompt = Column(Text, nullable=False)
    status = Column(String(50), default="pending", index=True)
    problem_understanding = Column(JSONB, nullable=True)
    task_decomposition = Column(JSONB, nullable=True)
    iteration_count = Column(Integer, default=0)
    max_iterations = Column(Integer, default=3)
    agent_ids = Column(JSONB, default=list)
    config = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    session_metadata = Column(JSONB, default=dict)

    # Relationships
    ideas = relationship("IdeaModel", back_populates="session", cascade="all, delete-orphan")
    clusters = relationship("ClusterModel", back_populates="session", cascade="all, delete-orphan")
    discussions = relationship("DiscussionModel", back_populates="session", cascade="all, delete-orphan")
    fusions = relationship("FusionModel", back_populates="session", cascade="all, delete-orphan")
    final_output = relationship("FinalOutputModel", back_populates="session", uselist=False, cascade="all, delete-orphan")


class IdeaModel(Base):
    __tablename__ = "ideas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    agent_type = Column(String(50), nullable=True, index=True)
    agent_id = Column(String(50), nullable=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=True)
    advantages = Column(JSONB, default=list)
    disadvantages = Column(JSONB, default=list)
    risks = Column(JSONB, default=list)
    assumptions = Column(JSONB, default=list)
    required_resources = Column(JSONB, default=list)
    confidence = Column(Float, default=0.0)
    evidence = Column(JSONB, default=list)
    references = Column(JSONB, default=list)
    category = Column(String(100), nullable=True)
    status = Column(String(20), default="active")
    normalized = Column(Boolean, default=False)
    raw_output = Column(JSONB, default=dict)
    embedding = Column(JSONB, nullable=True)  # Store embedding JSON representation if needed
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    session = relationship("SessionModel", back_populates="ideas")


class ClusterModel(Base):
    __tablename__ = "clusters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    idea_ids = Column(JSONB, default=list)
    average_confidence = Column(Float, default=0.0)
    total_support = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("SessionModel", back_populates="clusters")


class DiscussionModel(Base):
    __tablename__ = "discussions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    round_number = Column(Integer, default=1)
    agent_id = Column(String(50), nullable=False)
    target_idea_id = Column(UUID(as_uuid=True), ForeignKey("ideas.id"), nullable=True)
    content = Column(Text, nullable=False)
    post_type = Column(String(20), nullable=False)
    votes = Column(Integer, default=0)
    references = Column(JSONB, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("SessionModel", back_populates="discussions")


class FusionModel(Base):
    __tablename__ = "fusions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    source_idea_ids = Column(JSONB, default=list)
    how_combined = Column(Text, nullable=True)
    strengths = Column(JSONB, default=list)
    weaknesses = Column(JSONB, default=list)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("SessionModel", back_populates="fusions")


class FinalOutputModel(Base):
    __tablename__ = "final_outputs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, unique=True, index=True)
    executive_summary = Column(Text, nullable=False)
    selected_solution = Column(JSONB, nullable=False)
    reason = Column(Text, nullable=True)
    tradeoffs = Column(JSONB, default=list)
    implementation_plan = Column(JSONB, default=list)
    potential_risks = Column(JSONB, default=list)
    confidence = Column(Float, default=0.0)
    alternative_solutions = Column(JSONB, default=list)
    deliberation_metadata = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("SessionModel", back_populates="final_output")
