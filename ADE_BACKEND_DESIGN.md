# AI Deliberation Engine (ADE) — Backend Design Document

> **Status:** Draft v1  
> **Tujuan:** Panduan arsitektur backend untuk AI coding agent  
> **Stack:** FastAPI · LangGraph · Redis · PostgreSQL · Qdrant · Pydantic · Docker

---

## Daftar Isi

1. [Stack & Alasan](#1-stack--alasan)
2. [Arsitektur Sistem](#2-arsitektur-sistem)
3. [Service Layer](#3-service-layer)
4. [Data Model — Pydantic + SQLAlchemy](#4-data-model--pydantic--sqlalchemy)
5. [LLM Integration Layer](#5-llm-integration-layer)
6. [Agent Orchestrator — LangGraph](#6-agent-orchestrator--langgraph)
7. [Workflow Engine — Graph-based Pipeline](#7-workflow-engine--graph-based-pipeline)
8. [Redis — Cache & Message Bus](#8-redis--cache--message-bus)
9. [PostgreSQL — Database Schema](#9-postgresql--database-schema)
10. [Qdrant — Vector Memory](#10-qdrant--vector-memory)
11. [WebSocket — Real-time Communication](#11-websocket--real-time-communication)
12. [REST API Endpoints](#12-rest-api-endpoints)
13. [Docker Setup](#13-docker-setup)
14. [Configurasi System](#14-configurasi-system)
15. [Error Handling & Observability](#15-error-handling--observability)
16. [Roadmap & Plan](#16-roadmap--plan)

---

## 1. Stack & Alasan

| Teknologi | Versi | Fungsi | Alasan |
|---|---|---|---|
| **FastAPI** | 0.115+ | REST API + WebSocket | Async native, Pydantic built-in, OpenAPI auto, performa tinggi |
| **LangGraph** | 0.3+ | Agent orchestrator | Graph-based workflow, looping, branching, conditional edges |
| **Redis** | 7+ | Cache + Message Bus | Session state, pub/sub antar agent, rate limiting |
| **PostgreSQL** | 16+ | Database utama | Relational data, JSONB untuk flexibility, ACID compliance |
| **Qdrant** | 1.12+ | Vector database | Semantic search ide, similarity duplicate detection |
| **Pydantic** | 2+ | Validation + Schema | Semua input/output ter-typed, serialisasi otomatis |
| **SQLAlchemy** | 2.0+ | ORM | Async support, migration dengan Alembic |
| **Docker** | 27+ | Containerization | Development parity, deployment mudah |

### Kenapa Stack Ini

```
FastAPI ─── Async, auto-docs, Pydantic native → cocok untuk LLM-heavy app
    │
LangGraph ─── Graph-based workflow → mapping langsung ke ADE pipeline
    │
Redis ─── Pub/sub untuk real-time agent status → WebSocket backbone
    │
PostgreSQL ─── JSONB untuk flexible idea/session schema
    │
Qdrant ─── Vector similarity untuk duplicate detection + memory retrieval
```

---

## 2. Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client (Next.js)                         │
│                     WebSocket + REST API                        │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API Gateway (FastAPI)                         │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │  REST    │  │WebSocket │  │  SSE     │  │  Auth    │       │
│  │  Router  │  │  Handler │  │  Stream  │  │  Middle  │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Orchestrator (LangGraph)                      │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Problem  │→│  Task    │→│  Idea    │→│  Cross   │       │
│  │ Underst. │  │ Decomp.  │  │  Gen.    │  │  Review  │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│       │             │             │             │               │
│       ▼             ▼             ▼             ▼               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │   Idea   │→│  Cross   │→│  Fusion  │→│  Judge   │       │
│  │  Cluster  │  │  Review  │  │          │  │          │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│       │             │             │             │               │
│       └─────────────┴──────┬──────┴─────────────┘               │
│                            │                                    │
│                      ┌─────▼──────┐                            │
│                      │ Reflection │ ← loop jika perlu           │
│                      └────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Service Layer                                │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │  LLM     │  │  Agent   │  │ Memory  │  │  Pool    │       │
│  │  Service  │  │  Manager  │  │ Service │  │  Service │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└──────────┬───────────┬───────────┬───────────┬──────────────────┘
           │           │           │           │
           ▼           ▼           ▼           ▼
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
│  OpenAI  │  │  Redis   │  │PostgreSQL│  │  Qdrant  │
│  Ollama  │  │  Pub/Sub │  │  + JSONB │  │  Vector  │
│  Anthropic│  │  Cache   │  │          │  │  Search  │
│  Gemini   │  │          │  │          │  │          │
│  Custom   │  │          │  │          │  │          │
└──────────┘  └──────────┘  └──────────┘  └──────────┘
```

---

## 3. Service Layer

### Service Architecture

```
app/
├── api/                        # API Layer
│   ├── __init__.py
│   ├── deps.py                 # Dependency injection
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── sessions.py         # CRUD session
│   │   ├── agents.py           # Agent config
│   │   ├── ideas.py            # CRUD ideas
│   │   ├── history.py          # History & replay
│   │   └── health.py           # Health check
│   └── websocket/
│       ├── __init__.py
│       └── handler.py          # WebSocket connection manager
│
├── core/                       # Core configuration
│   ├── __init__.py
│   ├── config.py               # Settings via Pydantic
│   ├── security.py             # API key validation
│   └── logging.py              # Structured logging
│
├── models/                     # Pydantic models (domain)
│   ├── __init__.py
│   ├── session.py              # Session, Pipeline
│   ├── idea.py                 # Idea, Evidence, Risk
│   ├── agent.py                # Agent, AgentConfig
│   ├── cluster.py              # Cluster, Fusion
│   ├── discussion.py           # Post, Review
│   ├── judge.py                # Judgment, FinalOutput
│   └── memory.py               # Memory, VectorMemory
│
├── db/                         # Database layer
│   ├── __init__.py
│   ├── base.py                 # SQLAlchemy Base
│   ├── session.py              # DB session management
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── session.py
│   │   ├── idea.py
│   │   ├── agent.py
│   │   ├── discussion.py
│   │   └── memory.py
│   └── migrations/             # Alembic migrations
│       ├── env.py
│       └── versions/
│
├── services/                   # Business logic
│   ├── __init__.py
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py             # Abstract LLM interface
│   │   ├── openai_provider.py  # OpenAI / Azure OpenAI
│   │   ├── anthropic_provider.py
│   │   ├── gemini_provider.py
│   │   ├── ollama_provider.py  # Ollama local
│   │   ├── lm_studio_provider.py # LM Studio local
│   │   └── custom_provider.py  # Any OpenAI-compatible
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── manager.py          # Agent lifecycle
│   │   ├── prompts.py          # System prompt templates
│   │   └── registry.py         # Agent registry
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   ├── graph.py            # LangGraph definition
│   │   ├── nodes.py            # Graph node functions
│   │   └── conditions.py       # Edge conditions
│   ├── pool/
│   │   ├── __init__.py
│   │   ├── service.py          # Knowledge Pool CRUD
│   │   └── normalizer.py       # Idea normalization
│   ├── cluster/
│   │   ├── __init__.py
│   │   ├── service.py          # Clustering logic
│   │   └── duplicate.py        # Duplicate detection
│   ├── ranking/
│   │   ├── __init__.py
│   │   └── service.py          # Idea ranking engine
│   ├── fusion/
│   │   ├── __init__.py
│   │   └── service.py          # Idea fusion logic
│   ├── discussion/
│   │   ├── __init__.py
│   │   └── service.py          # Cross review + discussion
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── session_memory.py   # Redis-based session state
│   │   ├── vector_memory.py    # Qdrant vector storage
│   │   └── long_term_memory.py # PostgreSQL persistence
│   └── judge/
│       ├── __init__.py
│       └── service.py          # Judge evaluation
│
├── worker/                     # Background tasks
│   ├── __init__.py
│   ├── celery_app.py           # Celery (opsional)
│   └── tasks.py
│
├── main.py                     # FastAPI app entry point
├── Dockerfile
├── requirements.txt
├── alembic.ini
├── pyproject.toml
└── docker-compose.yml
```

---

## 4. Data Model — Pydantic + SQLAlchemy

### Domain Models (Pydantic v2)

#### Session

```python
# app/models/session.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID, uuid4

class SessionStatus(str, enum.Enum):
    PENDING = "pending"
    UNDERSTANDING = "understanding"
    DECOMPOSING = "decomposing"
    GENERATING = "generating"
    NORMALIZING = "normalizing"
    DEDUPLICATING = "deduplicating"
    CLUSTERING = "clustering"
    RANKING = "ranking"
    REVIEWING = "reviewing"
    REFLECTING = "reflecting"
    FUSING = "fusing"
    CONSENSUS = "consensus"
    JUDGING = "judging"
    COMPLETED = "completed"
    FAILED = "failed"

class SessionCreate(BaseModel):
    user_prompt: str = Field(..., min_length=1, max_length=10000)
    config_overrides: Optional[dict] = None

class ProblemUnderstanding(BaseModel):
    problem: str
    goal: str
    constraints: list[str] = []
    unknown_information: list[str] = []
    success_criteria: list[str] = []

class TaskDecomposition(BaseModel):
    subproblems: list[dict] = []

class Session(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    status: SessionStatus = SessionStatus.PENDING
    user_prompt: str
    problem_understanding: Optional[ProblemUnderstanding] = None
    task_decomposition: Optional[TaskDecomposition] = None
    iteration_count: int = 0
    max_iterations: int = Field(default=3, ge=1, le=10)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    agent_ids: list[str] = []
```

#### Idea

```python
# app/models/idea.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID, uuid4

class Evidence(BaseModel):
    title: str
    content: str
    source: Optional[str] = None
    url: Optional[str] = None

class Risk(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    mitigation: Optional[str] = None

class Idea(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    agent_type: str
    title: str
    summary: str
    reasoning: str
    advantages: list[str] = []
    disadvantages: list[str] = []
    risks: list[Risk] = []
    assumptions: list[str] = []
    required_resources: list[str] = []
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[Evidence] = []
    references: list[str] = []
    category: Optional[str] = None
    status: Literal["active", "merged", "deprecated"] = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    normalized: bool = False
    embedding: Optional[list[float]] = None  # Vector embedding
```

#### Agent

```python
# app/models/agent.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from uuid import UUID, uuid4

class AgentStatus(str, enum.Enum):
    IDLE = "idle"
    THINKING = "thinking"
    DONE = "done"
    REVIEWING = "reviewing"
    WAITING = "waiting"
    ERROR = "error"

class AgentConfig(BaseModel):
    agent_id: str
    name: str
    enabled: bool = True
    role: str
    system_prompt: str
    objective: str
    thinking_style: str
    constraints: list[str] = []
    output_schema: Optional[dict] = None
    priority_weight: float = Field(default=1.0, ge=0.0, le=2.0)
    max_ideas: int = Field(default=5, ge=1, le=10)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    model: str = Field(default="gpt-4o")
    provider: str = Field(default="openai")
```

#### Cluster

```python
# app/models/cluster.py
class Cluster(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    name: str
    description: Optional[str] = None
    idea_ids: list[UUID] = []
    average_confidence: float = 0.0
    total_support: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

#### Fusion

```python
# app/models/fusion.py
class Fusion(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    title: str
    description: str
    source_idea_ids: list[UUID] = []
    how_combined: str
    strengths: list[str] = []
    weaknesses: list[str] = []
    confidence: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

#### Judge

```python
# app/models/judge.py
class Candidate(BaseModel):
    candidate_id: str
    title: str
    strengths: list[str] = []
    weaknesses: list[str] = []
    tradeoffs: list[str] = []
    confidence: float = 0.0
    supporting_evidence_count: int = 0
    fusion_id: Optional[UUID] = None

class Judgment(BaseModel):
    selected_solution: str
    decision_type: Literal["best_solution", "hybrid_solution"]
    reason: str
    strengths: list[str] = []
    weaknesses: list[str] = []
    confidence: float = 0.0
    alternative_solutions_considered: list[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

#### FinalOutput

```python
# app/models/final_output.py
class ImplementationPhase(BaseModel):
    phase: int
    title: str
    tasks: list[str] = []
    estimated_effort: Optional[str] = None

class FinalRisk(BaseModel):
    risk: str
    mitigation: str
    severity: Literal["low", "medium", "high"]

class AlternativeSolution(BaseModel):
    title: str
    reason_not_selected: str

class DeliberationMetadata(BaseModel):
    total_agents_involved: int
    total_ideas_generated: int
    total_iterations: int
    duration_ms: int
    session_id: UUID

class FinalOutput(BaseModel):
    executive_summary: str
    problem: str
    selected_solution: dict
    reason: str
    tradeoffs: list[str] = []
    implementation_plan: list[ImplementationPhase] = []
    potential_risks: list[FinalRisk] = []
    confidence: float = 0.0
    alternative_solutions: list[AlternativeSolution] = []
    deliberation_metadata: DeliberationMetadata
```

#### Discussion

```python
# app/models/discussion.py
class DiscussionPost(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    round_number: int
    agent_id: str
    target_idea_id: Optional[UUID] = None
    content: str
    post_type: Literal["argument", "critique", "support", "suggestion"]
    votes: int = 0
    references: list[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CrossReview(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    reviewer: str
    target_idea_id: UUID
    weaknesses: list[str] = []
    duplication_notes: list[str] = []
    fusion_opportunities: list[str] = []
    inconsistencies: list[str] = []
    suggested_improvements: list[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

#### Memory

```python
# app/models/memory.py
class MemoryEntry(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    memory_type: Literal["session", "knowledge", "long_term", "vector"]
    content: dict
    embedding: Optional[list[float]] = None
    metadata: dict = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    ttl: Optional[int] = None  # seconds, untuk session memory
```

---

## 5. LLM Integration Layer

### Abstract Base Provider

```python
# app/services/llm/base.py
from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Optional

class LLMConfig(BaseModel):
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 60

class LLMProvider(ABC):
    """Abstract base for all LLM providers."""

    def __init__(self, config: LLMConfig):
        self.config = config

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        """Generate a response from the LLM."""
        ...

    @abstractmethod
    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream response tokens."""
        ...

    @abstractmethod
    async def get_embedding(self, text: str) -> list[float]:
        """Get embedding vector for text."""
        ...
```

### Provider Implementations

```
app/services/llm/
├── base.py                    # Abstract provider
├── openai_provider.py         # OpenAI + Azure OpenAI
├── anthropic_provider.py      # Anthropic Claude
├── gemini_provider.py         # Google Gemini
├── ollama_provider.py         # Ollama (local)
├── lm_studio_provider.py      # LM Studio (local)
└── custom_provider.py         # Any OpenAI-compatible API
```

#### Provider Matrix

| Provider | Library | Embedding Support | Streaming |
|---|---|---|---|
| **OpenAI** | `openai` | ✅ `text-embedding-3-*` | ✅ |
| **Anthropic** | `anthropic` | ❌ (via OpenAI fallback) | ✅ |
| **Gemini** | `google-generativeai` | ✅ | ✅ |
| **Ollama** | `openai` client (compatible) | ✅ `nomic-embed-text` dll | ✅ |
| **LM Studio** | `openai` client (compatible) | ✅ (if model supports) | ✅ |
| **Custom** | `httpx` / `openai` client | ✅ (configurable) | ✅ |

#### Provider Factory

```python
# app/services/llm/__init__.py
from app.core.config import settings

class LLMFactory:
    """Factory to create LLM providers based on config."""

    _providers: dict[str, type[LLMProvider]] = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
        "lm_studio": LMStudioProvider,
        "custom": CustomProvider,
    }

    @classmethod
    def create(cls, provider: str, config: LLMConfig) -> LLMProvider:
        if provider not in cls._providers:
            raise ValueError(f"Unknown provider: {provider}")
        return cls._providers[provider](config)

    @classmethod
    def register(cls, name: str, provider_cls: type[LLMProvider]):
        """Allow registering custom providers at runtime."""
        cls._providers[name] = provider_cls
```

#### Environment Configuration

```env
# .env — Provider configurations

# --- Default Provider ---
ADE_LLM_DEFAULT_PROVIDER=openai
ADE_LLM_DEFAULT_MODEL=gpt-4o

# --- OpenAI ---
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# --- Anthropic ---
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-sonnet-4-20250514

# --- Gemini ---
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-2.5-flash

# --- Ollama (Local) ---
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# --- LM Studio (Local) ---
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_MODEL=local-model
LM_STUDIO_EMBEDDING_MODEL=local-embedding-model

# --- Custom (OpenAI-compatible) ---
CUSTOM_BASE_URL=https://your-custom-api.com/v1
CUSTOM_API_KEY=custom-key
CUSTOM_MODEL=custom-model
```

#### Per-Agent Provider Assignment

Setiap agent bisa pakai provider/model berbeda:

```json
{
  "agents": {
    "analyst": {
      "provider": "openai",
      "model": "gpt-4o",
      "temperature": 0.3
    },
    "creative": {
      "provider": "anthropic",
      "model": "claude-sonnet-4-20250514",
      "temperature": 0.9
    },
    "researcher": {
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "temperature": 0.5
    },
    "security": {
      "provider": "ollama",
      "model": "llama3.2",
      "temperature": 0.2
    }
  }
}
```

---

## 6. Agent Orchestrator — LangGraph

### Graph Structure

```python
# app/services/orchestrator/graph.py
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional, Annotated
from uuid import UUID

# === State Definition ===

class DeliberationState(TypedDict):
    """Global state yang di-pass antar node."""
    session_id: UUID
    user_prompt: str
    iteration_count: int
    max_iterations: int

    # Stage outputs
    problem_understanding: Optional[dict]
    task_decomposition: Optional[dict]
    ideas: list[dict]              # All ideas from all agents
    normalized_ideas: list[dict]
    duplicates: list[dict]
    clusters: list[dict]
    rankings: list[dict]
    cross_reviews: list[dict]
    reflection_result: Optional[dict]
    fusions: list[dict]
    candidates: list[dict]
    judgment: Optional[dict]
    final_output: Optional[dict]

    # Control
    current_stage: str
    error: Optional[str]
    status: str

# === Graph Nodes ===

def problem_understanding_node(state: DeliberationState) -> dict:
    """Stage 1: Problem Understanding"""
    # Panggil LLM untuk analisis masalah
    result = llm_service.analyze_problem(state["user_prompt"])
    return {"problem_understanding": result, "current_stage": "understanding"}

def task_decomposition_node(state: DeliberationState) -> dict:
    """Stage 2: Task Decomposition"""
    result = llm_service.decompose_tasks(state["problem_understanding"])
    return {"task_decomposition": result, "current_stage": "decomposing"}

def idea_generation_node(state: DeliberationState) -> dict:
    """Stage 3: Parallel Idea Generation"""
    # Panggil semua agent secara parallel
    ideas = agent_manager.generate_all_ideas(
        problem=state["problem_understanding"],
        tasks=state["task_decomposition"],
    )
    return {"ideas": ideas, "current_stage": "generating"}

def normalization_node(state: DeliberationState) -> dict:
    """Normalize all ideas to standard format."""
    normalized = pool_service.normalize_ideas(state["ideas"])
    return {"normalized_ideas": normalized, "current_stage": "normalizing"}

def duplicate_detection_node(state: DeliberationState) -> dict:
    """Detect and merge duplicate ideas."""
    duplicates = pool_service.detect_duplicates(state["normalized_ideas"])
    return {"duplicates": duplicates, "current_stage": "deduplicating"}

def clustering_node(state: DeliberationState) -> dict:
    """Cluster ideas by theme."""
    clusters = cluster_service.cluster_ideas(state["normalized_ideas"])
    return {"clusters": clusters, "current_stage": "clustering"}

def ranking_node(state: DeliberationState) -> dict:
    """Rank ideas based on configurable formula."""
    rankings = ranking_service.rank_ideas(
        ideas=state["normalized_ideas"],
        clusters=state["clusters"],
    )
    return {"rankings": rankings, "current_stage": "ranking"}

def cross_review_node(state: DeliberationState) -> dict:
    """Agents review each other's ideas."""
    reviews = agent_manager.cross_review_all(
        ideas=state["normalized_ideas"],
        rankings=state["rankings"],
    )
    return {"cross_reviews": reviews, "current_stage": "reviewing"}

def reflection_node(state: DeliberationState) -> dict:
    """Reflection agent checks for blind spots."""
    reflection = agent_manager.run_reflection(
        state=state,
        reviews=state["cross_reviews"],
    )
    return {"reflection_result": reflection, "current_stage": "reflecting"}

def fusion_node(state: DeliberationState) -> dict:
    """Fuse top ideas into combined solutions."""
    fusions = fusion_service.generate_fusions(
        ideas=state["normalized_ideas"],
        rankings=state["rankings"],
        reviews=state["cross_reviews"],
    )
    return {"fusions": fusions, "current_stage": "fusing"}

def consensus_node(state: DeliberationState) -> dict:
    """Build candidate solutions for the judge."""
    candidates = fusion_service.build_candidates(
        fusions=state["fusions"],
        rankings=state["rankings"],
    )
    return {"candidates": candidates, "current_stage": "consensus"}

def judge_node(state: DeliberationState) -> dict:
    """Judge selects the best solution."""
    judgment = judge_service.evaluate(
        candidates=state["candidates"],
        success_criteria=state["problem_understanding"]["success_criteria"],
    )
    return {"judgment": judgment, "current_stage": "judging"}

def final_output_node(state: DeliberationState) -> dict:
    """Generate final formatted output."""
    output = judge_service.generate_final_output(state)
    return {"final_output": output, "current_stage": "completed", "status": "completed"}

# === Edge Conditions ===

def reflection_condition(state: DeliberationState) -> str:
    """Decide whether to iterate or proceed."""
    reflection = state.get("reflection_result", {})
    if reflection.get("status") == "needs_revision":
        state["iteration_count"] += 1
        if state["iteration_count"] >= state["max_iterations"]:
            return "proceed"  # Force proceed after max iterations
        return "revise"
    return "proceed"

# === Build Graph ===

def build_deliberation_graph() -> StateGraph:
    """Construct the LangGraph for ADE pipeline."""

    workflow = StateGraph(DeliberationState)

    # Add nodes
    workflow.add_node("problem_understanding", problem_understanding_node)
    workflow.add_node("task_decomposition", task_decomposition_node)
    workflow.add_node("idea_generation", idea_generation_node)
    workflow.add_node("normalization", normalization_node)
    workflow.add_node("duplicate_detection", duplicate_detection_node)
    workflow.add_node("clustering", clustering_node)
    workflow.add_node("ranking", ranking_node)
    workflow.add_node("cross_review", cross_review_node)
    workflow.add_node("reflection", reflection_node)
    workflow.add_node("fusion", fusion_node)
    workflow.add_node("consensus", consensus_node)
    workflow.add_node("judge", judge_node)
    workflow.add_node("final_output", final_output_node)

    # Linear pipeline edges
    workflow.add_edge("problem_understanding", "task_decomposition")
    workflow.add_edge("task_decomposition", "idea_generation")
    workflow.add_edge("idea_generation", "normalization")
    workflow.add_edge("normalization", "duplicate_detection")
    workflow.add_edge("duplicate_detection", "clustering")
    workflow.add_edge("clustering", "ranking")
    workflow.add_edge("ranking", "cross_review")
    workflow.add_edge("cross_review", "reflection")

    # Conditional: reflection → revise or proceed
    workflow.add_conditional_edges(
        "reflection",
        reflection_condition,
        {
            "revise": "cross_review",     # Loop back to review
            "proceed": "fusion",          # Continue forward
        }
    )

    workflow.add_edge("fusion", "consensus")
    workflow.add_edge("consensus", "judge")
    workflow.add_edge("judge", "final_output")
    workflow.add_edge("final_output", END)

    # Set entry point
    workflow.set_entry_point("problem_understanding")

    return workflow.compile()
```

### Graph Visualization

```
                    ┌──────────────────────┐
                    │  Problem Understd.    │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Task Decomposition   │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │   Idea Generation    │  ← Parallel: semua agent
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │    Normalization      │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Duplicate Detection  │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │     Clustering        │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │      Ranking          │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │    Cross Review       │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │     Reflection        │◄────┐
                    └──────────┬───────────┘     │
                               │                 │
                      ┌────────▼────────┐        │
                      │  needs_revision │────────┘
                      │  vs proceed     │  (loop jika blind spot)
                      └────────┬────────┘
                               │ proceed
                    ┌──────────▼───────────┐
                    │   Idea Fusion         │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Consensus Builder    │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │       Judge           │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │   Final Output        │
                    └──────────────────────┘
```

---

## 7. Workflow Engine — Graph-based Pipeline

### Runtime Execution

```python
# app/services/orchestrator/runner.py
import asyncio
from app.services.llm import LLMFactory
from app.db.session import get_db_session
from app.services.agent.manager import AgentManager
from app.services.memory.session_memory import SessionMemory

class DeliberationRunner:
    """Runs the deliberation graph for a session."""

    def __init__(self, session_id: UUID, config: dict):
        self.session_id = session_id
        self.config = config
        self.graph = build_deliberation_graph()
        self.agent_manager = AgentManager(config)
        self.memory = SessionMemory(session_id)
        self.ws_manager = WebSocketManager()  # For real-time updates

    async def run(self, user_prompt: str) -> dict:
        """Execute the full deliberation pipeline."""

        initial_state: DeliberationState = {
            "session_id": self.session_id,
            "user_prompt": user_prompt,
            "iteration_count": 0,
            "max_iterations": self.config.get("max_iterations", 3),
            "ideas": [],
            "normalized_ideas": [],
            "duplicates": [],
            "clusters": [],
            "rankings": [],
            "cross_reviews": [],
            "fusions": [],
            "candidates": [],
            "current_stage": "pending",
            "error": None,
            "status": "running",
        }

        # Stream events via WebSocket
        async for event in self.graph.astream_events(initial_state, version="v1"):
            await self._handle_event(event)

        # Get final state
        final_state = await self.graph.ainvoke(initial_state)
        return final_state["final_output"]

    async def _handle_event(self, event: dict):
        """Process graph events and broadcast via WebSocket."""
        kind = event.get("event")

        if kind == "on_chain_start":
            await self.ws_manager.broadcast(self.session_id, {
                "type": "stage_start",
                "stage": event["name"],
                "timestamp": datetime.utcnow().isoformat(),
            })

        elif kind == "on_chain_end":
            await self.ws_manager.broadcast(self.session_id, {
                "type": "stage_complete",
                "stage": event["name"],
                "timestamp": datetime.utcnow().isoformat(),
            })

        elif kind == "on_custom_event":
            # Custom events from agent (e.g., idea generated, review submitted)
            await self.ws_manager.broadcast(self.session_id, event["data"])
```

### Event Streaming

Semua event di-publish ke Redis Pub/Sub, lalu diteruskan ke WebSocket client:

```
LangGraph Node ──➤ Redis Pub/Sub ──➤ WebSocket Manager ──➤ Client
                      topic: session:{session_id}:events
```

---

## 8. Redis — Cache & Message Bus

### Redis Usage

| Use Case | Key Pattern | TTL | Data Type |
|---|---|---|---|
| **Session State** | `session:{id}:state` | Until session ends | Hash |
| **Agent Status** | `session:{id}:agent:{agent_id}:status` | Until session ends | String |
| **Idea Cache** | `session:{id}:ideas` | Until session ends | Set |
| **Rate Limiting** | `ratelimit:{ip}:{endpoint}` | 60s | Sorted Set |
| **Pub/Sub Events** | `session:{id}:events` | — | Pub/Sub Channel |
| **Job Queue** | `queue:deliberation:{id}` | — | List |
| **Config Cache** | `config:agents` | 300s | Hash |

### Message Bus (Pub/Sub)

```
Channel: session:{session_id}:events

Events published:
  ├── agent.status_changed     → {agent_id, status, progress}
  ├── agent.idea_generated     → {agent_id, idea_id, title, confidence}
  ├── stage.started            → {stage_name, timestamp}
  ├── stage.completed          → {stage_name, timestamp, summary}
  ├── cluster.formed           → {cluster_id, name, idea_count}
  ├── fusion.created           → {fusion_id, title, source_count}
  ├── judge.decided            → {solution_id, confidence}
  └── error                    → {stage, message, severity}
```

### Redis Session State

```python
# app/services/memory/session_memory.py
import redis.asyncio as redis
from app.core.config import settings

class SessionMemory:
    """Redis-based session state management."""

    def __init__(self, session_id: UUID, redis_client: redis.Redis = None):
        self.session_id = session_id
        self.redis = redis_client or redis.from_url(settings.REDIS_URL)

    async def set_state(self, key: str, value: dict):
        await self.redis.hset(
            f"session:{self.session_id}:state",
            key,
            json.dumps(value, default=str)
        )

    async def get_state(self, key: str) -> Optional[dict]:
        data = await self.redis.hget(
            f"session:{self.session_id}:state", key
        )
        return json.loads(data) if data else None

    async def publish_event(self, event: dict):
        await self.redis.publish(
            f"session:{self.session_id}:events",
            json.dumps(event, default=str)
        )

    async def set_agent_status(self, agent_id: str, status: str, progress: float = 0):
        await self.redis.hset(
            f"session:{self.session_id}:agent:{agent_id}",
            mapping={"status": status, "progress": progress, "updated_at": datetime.utcnow().isoformat()}
        )
        await self.publish_event({
            "type": "agent.status_changed",
            "agent_id": agent_id,
            "status": status,
            "progress": progress,
        })

    async def get_session_stats(self) -> dict:
        stats = await self.redis.hgetall(f"session:{self.session_id}:state")
        return {k.decode(): json.loads(v) if isinstance(v, bytes) else v for k, v in stats.items()}
```

---

## 9. PostgreSQL — Database Schema

### ER Diagram (Text)

```
┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│     sessions      │       │      ideas        │       │     agents       │
├──────────────────┤       ├──────────────────┤       ├──────────────────┤
│ id (UUID) PK     │──1:N──│ id (UUID) PK     │       │ id (VARCHAR) PK  │
│ user_prompt TEXT  │       │ session_id (FK)  │       │ name VARCHAR     │
│ status VARCHAR   │       │ agent_id VARCHAR  │       │ role VARCHAR     │
│ problem_understd │       │ title VARCHAR    │       │ system_prompt TXT│
│ task_decomp JSONB│       │ summary TEXT     │       │ config JSONB     │
│ iteration_count  │       │ reasoning TEXT   │       │ enabled BOOL     │
│ max_iterations   │       │ advantages JSONB │       │ created_at       │
│ agent_ids JSONB  │       │ disadvantages    │       └──────────────────┘
│ config JSONB     │       │ risks JSONB      │
│ created_at       │       │ assumptions JSONB│       ┌──────────────────┐
│ updated_at       │       │ confidence FLOAT │       │    clusters      │
│ completed_at     │       │ evidence JSONB   │       ├──────────────────┤
│ metadata JSONB   │       │ references JSONB │       │ id (UUID) PK     │
└──────────────────┘       │ embedding VECTOR │──N:1──│ session_id (FK)  │
         │                  │ status VARCHAR   │       │ name VARCHAR     │
         │                  │ created_at       │       │ description TEXT │
         │                  └──────────────────┘       │ idea_ids UUID[]  │
         │                         │                   │ avg_confidence   │
         │                         │                   │ created_at       │
         │                         │                   └──────────────────┘
         │                         │
         │    ┌─────────────────────────────────────┐
         │    │          discussions                 │
         │    ├─────────────────────────────────────┤
         └──N:1│ id (UUID) PK                      │
              │ session_id (FK)                    │
              │ round_number INT                   │
              │ agent_id VARCHAR                   │
              │ target_idea_id UUID (FK)           │
              │ content TEXT                       │
              │ post_type VARCHAR                  │
              │ votes INT                          │
              │ references JSONB                   │
              │ created_at                         │
              └─────────────────────────────────────┘

┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│    fusions       │       │    judgments      │       │  final_outputs   │
├──────────────────┤       ├──────────────────┤       ├──────────────────┤
│ id (UUID) PK     │       │ id (UUID) PK     │       │ id (UUID) PK     │
│ session_id (FK)  │       │ session_id (FK)  │       │ session_id (FK)  │
│ title VARCHAR    │       │ selected_sol     │       │ executive_summary│
│ description TEXT │       │ decision_type    │       │ selected_sol JSONB│
│ source_idea_ids  │       │ reason TEXT      │       │ impl_plan JSONB   │
│ how_combined TEXT│       │ strengths JSONB  │       │ risks JSONB       │
│ strengths JSONB  │       │ weaknesses JSONB │       │ metadata JSONB    │
│ weaknesses JSONB │       │ confidence FLOAT │       │ created_at       │
│ confidence FLOAT │       │ alternatives     │       └──────────────────┘
│ created_at       │       │ created_at       │
└──────────────────┘       └──────────────────┘

┌──────────────────┐       ┌──────────────────┐
│  cross_reviews   │       │   vector_memory  │
├──────────────────┤       ├──────────────────┤
│ id (UUID) PK     │       │ id (UUID) PK     │
│ session_id (FK)  │       │ session_id (FK)  │
│ reviewer VARCHAR │       │ memory_type      │
│ target_idea (FK) │       │ content JSONB    │
│ weaknesses JSONB │       │ embedding VECTOR │
│ fusion_opp JSONB │       │ metadata JSONB   │
│ inconsistencies  │       │ created_at       │
│ improvements     │       └──────────────────┘
│ created_at       │
└──────────────────┘
```

### SQLAlchemy Models

```python
# app/db/models/session.py
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, JSON, Uuid
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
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
    metadata = Column(JSONB, default=dict)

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
    agent_type = Column(String(50), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    summary = Column(Text, nullable=False)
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
    embedding = Column(ARRAY(Float), nullable=True)  # PostgreSQL vector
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
```

---

## 10. Qdrant — Vector Memory

### Vector Collections

```python
# app/services/memory/vector_memory.py
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, Range, MatchValue
)
from app.core.config import settings

class VectorMemory:
    """Qdrant-based vector storage for semantic search."""

    def __init__(self):
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            grpc_port=settings.QDRANT_GRPC_PORT,
            prefer_grpc=True,
        )

    async def init_collections(self):
        """Initialize required collections."""
        collections = {
            "ideas": VectorParams(size=1536, distance=Distance.COSINE),
            "sessions": VectorParams(size=1536, distance=Distance.COSINE),
            "long_term_memory": VectorParams(size=1536, distance=Distance.COSINE),
        }

        for name, params in collections.items():
            try:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=params,
                )
            except Exception:
                pass  # Collection already exists

    async def store_idea_embedding(
        self,
        idea_id: str,
        embedding: list[float],
        payload: dict
    ):
        """Store idea embedding in Qdrant."""
        self.client.upsert(
            collection_name="ideas",
            points=[PointStruct(
                id=idea_id,
                vector=embedding,
                payload=payload,
            )]
        )

    async def search_similar_ideas(
        self,
        embedding: list[float],
        session_id: Optional[str] = None,
        limit: int = 10,
        threshold: float = 0.75,
    ) -> list[dict]:
        """Search for semantically similar ideas."""
        filter_query = None
        if session_id:
            filter_query = Filter(
                must=[FieldCondition(
                    key="session_id",
                    match=MatchValue(value=session_id)
                )]
            )

        results = self.client.search(
            collection_name="ideas",
            query_vector=embedding,
            limit=limit,
            score_threshold=threshold,
            query_filter=filter_query,
        )

        return [
            {
                "id": hit.id,
                "score": hit.score,
                "payload": hit.payload,
            }
            for hit in results
        ]

    async def store_long_term_memory(
        self,
        memory_id: str,
        embedding: list[float],
        payload: dict
    ):
        """Store long-term memory for future sessions."""
        self.client.upsert(
            collection_name="long_term_memory",
            points=[PointStruct(
                id=memory_id,
                vector=embedding,
                payload=payload,
            )]
        )

    async def recall_relevant_memories(
        self,
        embedding: list[float],
        limit: int = 5,
    ) -> list[dict]:
        """Retrieve relevant memories from past sessions."""
        results = self.client.search(
            collection_name="long_term_memory",
            query_vector=embedding,
            limit=limit,
        )
        return [{"id": hit.id, "score": hit.score, "payload": hit.payload} for hit in results]
```

### Vector Usage dalam Pipeline

```
                    ┌─────────────────────┐
                    │  Idea Generation     │
                    │                     │
                    │  Setiap ide dibuat   │
                    │  → embedding vektor  │
                    └─────────┬───────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │  Duplicate Detection │←── Cari similarity > 0.85
                    │                     │    di Qdrant collection "ideas"
                    │  Gunakan embedding   │
                    │  untuk cari duplikat │
                    └─────────┬───────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │  Idea Clustering     │←── Group berdasarkan
                    │                     │    cosine similarity
                    │  K-means / HDBSCAN   │
                    │  di vector space     │
                    └─────────┬───────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │  Long-term Memory    │
                    │                     │
                    │  Simpan keputusan    │
                    │  penting ke Qdrant   │
                    │  untuk sesi depan    │
                    └─────────────────────┘
```

---

## 11. WebSocket — Real-time Communication

### WebSocket Manager

```python
# app/api/websocket/handler.py
from fastapi import WebSocket, WebSocketDisconnect
from app.services.memory.session_memory import SessionMemory
import json

class WebSocketManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        # {session_id: {client_id: WebSocket}}
        self.active_connections: dict[UUID, dict[str, WebSocket]] = {}

    async def connect(self, session_id: UUID, client_id: str, websocket: WebSocket):
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = {}
        self.active_connections[session_id][client_id] = websocket

    async def disconnect(self, session_id: UUID, client_id: str):
        if session_id in self.active_connections:
            self.active_connections[session_id].pop(client_id, None)
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]

    async def broadcast(self, session_id: UUID, message: dict):
        """Broadcast message to all clients in a session."""
        connections = self.active_connections.get(session_id, {})
        disconnected = []

        for client_id, ws in connections.items():
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(client_id)

        for client_id in disconnected:
            await self.disconnect(session_id, client_id)

    async def send_to_client(self, session_id: UUID, client_id: str, message: dict):
        ws = self.active_connections.get(session_id, {}).get(client_id)
        if ws:
            await ws.send_json(message)


# Singleton
ws_manager = WebSocketManager()


# WebSocket endpoint
@app.websocket("/ws/{session_id}/{client_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: UUID,
    client_id: str,
):
    await ws_manager.connect(session_id, client_id, websocket)

    # Subscribe to Redis pub/sub for this session
    redis_client = redis.from_url(settings.REDIS_URL)
    pubsub = redis_client.pubsub()
    await pubsub.subscribe(f"session:{session_id}:events")

    try:
        # Listen for Redis messages and forward to WebSocket
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                await websocket.send_json(data)

            # Also listen for client messages (pause, cancel, etc.)
            try:
                client_msg = await websocket.receive_json()
                await handle_client_message(session_id, client_id, client_msg)
            except WebSocketDisconnect:
                break

    except Exception:
        pass
    finally:
        await ws_manager.disconnect(session_id, client_id)
        await pubsub.unsubscribe(f"session:{session_id}:events")
```

### Event Types (Client → Server)

```json
{
  "type": "session.start",
  "user_prompt": "Bagaimana membangun aplikasi rekomendasi game?"
}

{
  "type": "session.pause",
  "session_id": "uuid"
}

{
  "type": "session.resume",
  "session_id": "uuid"
}

{
  "type": "session.cancel",
  "session_id": "uuid"
}

{
  "type": "session.configure",
  "session_id": "uuid",
  "config": {
    "agents": ["analyst", "engineer", "critic"],
    "max_iterations": 5
  }
}

{
  "type": "query.ideas",
  "session_id": "uuid",
  "filter": {
    "agent": "analyst",
    "min_confidence": 0.8
  }
}
```

### Event Types (Server → Client)

```json
{
  "type": "session.started",
  "session_id": "uuid",
  "timestamp": "2026-06-29T10:00:00Z"
}

{
  "type": "stage.started",
  "stage": "idea_generation",
  "timestamp": "2026-06-29T10:00:05Z"
}

{
  "type": "agent.status_changed",
  "agent_id": "analyst",
  "status": "thinking",
  "progress": 0.45,
  "message": "Menganalisis data pattern..."
}

{
  "type": "agent.idea_generated",
  "agent_id": "analyst",
  "idea": {
    "id": "uuid",
    "title": "Hybrid Recommendation",
    "confidence": 0.94,
    "summary": "Gabungan collaborative + content-based..."
  }
}

{
  "type": "agent.idea_complete",
  "agent_id": "analyst",
  "total_ideas": 5,
  "timestamp": "2026-06-29T10:00:23Z"
}

{
  "type": "stage.completed",
  "stage": "idea_generation",
  "summary": {
    "total_ideas": 24,
    "agents_contributing": 7
  }
}

{
  "type": "cluster.formed",
  "cluster": {
    "id": "uuid",
    "name": "Machine Learning",
    "idea_count": 8,
    "avg_confidence": 0.87
  }
}

{
  "type": "fusion.created",
  "fusion": {
    "id": "uuid",
    "title": "Secure Hybrid Recommendation",
    "source_count": 3,
    "confidence": 0.92
  }
}

{
  "type": "judge.decided",
  "judgment": {
    "selected_solution": "Secure Hybrid",
    "confidence": 0.92,
    "reason": "...
  }
}

{
  "type": "session.completed",
  "session_id": "uuid",
  "duration_ms": 263000,
  "total_ideas": 34,
  "total_iterations": 2
}

{
  "type": "error",
  "stage": "idea_generation",
  "agent_id": "researcher",
  "message": "LLM timeout after 60s",
  "severity": "warning"
}
```

---

## 12. REST API Endpoints

### Sessions

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/sessions` | Create new deliberation session |
| `GET` | `/api/v1/sessions` | List all sessions (with pagination) |
| `GET` | `/api/v1/sessions/{id}` | Get session details |
| `PATCH` | `/api/v1/sessions/{id}` | Update session (pause/cancel) |
| `DELETE` | `/api/v1/sessions/{id}` | Delete session and all data |
| `POST` | `/api/v1/sessions/{id}/start` | Start deliberation |
| `POST` | `/api/v1/sessions/{id}/pause` | Pause deliberation |
| `POST` | `/api/v1/sessions/{id}/resume` | Resume deliberation |
| `POST` | `/api/v1/sessions/{id}/cancel` | Cancel deliberation |

### Ideas

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/sessions/{id}/ideas` | List all ideas in session |
| `GET` | `/api/v1/sessions/{id}/ideas/{idea_id}` | Get idea details |
| `GET` | `/api/v1/sessions/{id}/ideas/search` | Search ideas with filters |
| `PATCH` | `/api/v1/sessions/{id}/ideas/{idea_id}` | Update idea (e.g., category) |

### Agents

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/agents` | List all available agents |
| `GET` | `/api/v1/agents/{agent_id}` | Get agent details |
| `PATCH` | `/api/v1/agents/{agent_id}` | Update agent config |
| `POST` | `/api/v1/agents/custom` | Register custom agent |

### Clusters

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/sessions/{id}/clusters` | List clusters |
| `GET` | `/api/v1/sessions/{id}/clusters/{cluster_id}` | Get cluster detail |

### Fusion

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/sessions/{id}/fusions` | List fusions |
| `GET` | `/api/v1/sessions/{id}/fusions/{fusion_id}` | Get fusion detail |
| `POST` | `/api/v1/sessions/{id}/fusions` | Manual fusion (user override) |

### Judge

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/sessions/{id}/judge` | Get judgment result |
| `GET` | `/api/v1/sessions/{id}/final-output` | Get final output |
| `POST` | `/api/v1/sessions/{id}/rerun` | Rerun with different config |

### History

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/history` | List all completed sessions |
| `GET` | `/api/v1/history/{id}` | Get session replay data |
| `GET` | `/api/v1/history/{id}/timeline` | Get timeline events |

### Configuration

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/config` | Get current system config |
| `PATCH` | `/api/v1/config` | Update system config |
| `GET` | `/api/v1/config/providers` | List available LLM providers |
| `POST` | `/api/v1/config/providers/test` | Test LLM provider connection |

### Health

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Basic health check |
| `GET` | `/health/ready` | Readiness check (all services) |
| `GET` | `/health/llm` | LLM provider health |
| `GET` | `/health/db` | Database health |
| `GET` | `/health/redis` | Redis health |
| `GET` | `/health/qdrant` | Qdrant health |

### WebSocket

| Endpoint | Description |
|---|---|
| `WS /ws/{session_id}/{client_id}` | Real-time session updates |

---

## 13. Docker Setup

### Docker Compose

```yaml
# docker-compose.yml
version: "3.9"

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
      qdrant:
        condition: service_started
    volumes:
      - ./app:/app/app
      - ./alembic:/app/alembic
    command: >
      sh -c "alembic upgrade head &&
             uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
    networks:
      - ade-network

  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ade
      POSTGRES_PASSWORD: ade_password
      POSTGRES_DB: ade_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ade"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - ade-network

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    networks:
      - ade-network

  qdrant:
    image: qdrant/qdrant:v1.12
    ports:
      - "6333:6333"  # REST API
      - "6334:6334"  # gRPC
    volumes:
      - qdrant_data:/qdrant/storage
    networks:
      - ade-network

  # Optional: untuk background tasks
  # worker:
  #   build: .
  #   command: celery -A app.worker.celery_app worker --loglevel=info
  #   depends_on:
  #     - redis
  #   env_file:
  #     - .env
  #   networks:
  #     - ade-network

volumes:
  postgres_data:
  redis_data:
  qdrant_data:

networks:
  ade-network:
    driver: bridge
```

### Dockerfile

```dockerfile
# Dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### requirements.txt

```txt
# FastAPI & Server
fastapi==0.115.6
uvicorn[standard]==0.34.0
python-multipart==0.0.18

# WebSocket
websockets==14.1

# LangGraph & LangChain
langgraph==0.3.14
langchain==0.3.17
langchain-openai==0.3.5
langchain-anthropic==0.3.8
langchain-google-genai==2.1.1

# LLM Providers
openai==1.61.0
anthropic==0.49.0
google-generativeai==0.8.4
httpx==0.28.1

# Database
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.14.0
psycopg2-binary==2.9.10

# Redis
redis[hiredis]==5.2.1

# Vector DB
qdrant-client==1.12.1

# Validation
pydantic==2.10.4
pydantic-settings==2.7.1

# Observability
loguru==0.7.3
prometheus-fastapi-instrumentator==7.0.1

# Background Tasks (optional)
# celery==5.4.0

# Dev
python-dotenv==1.0.1
```

---

## 14. Configurasi System

### Pydantic Settings

```python
# app/core/config.py
from pydantic_settings import BaseSettings
from typing import Optional
from pydantic import Field

class Settings(BaseSettings):
    # App
    APP_NAME: str = "ADE Backend"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "change-this-in-production"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://ade:ade_password@localhost:5432/ade_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_PREFER_GRPC: bool = True

    # Default LLM Provider
    LLM_DEFAULT_PROVIDER: str = "openai"
    LLM_DEFAULT_MODEL: str = "gpt-4o"
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 3

    # Provider API Keys
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Local Providers
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    LM_STUDIO_BASE_URL: str = "http://localhost:1234/v1"
    LM_STUDIO_MODEL: str = "local-model"

    CUSTOM_BASE_URL: Optional[str] = None
    CUSTOM_API_KEY: Optional[str] = None
    CUSTOM_MODEL: Optional[str] = None

    # Deliberation defaults
    MAX_AGENTS_PER_SESSION: int = 10
    MIN_IDEAS_PER_AGENT: int = 3
    MAX_IDEAS_PER_AGENT: int = 5
    MAX_ITERATIONS: int = 3
    SIMILARITY_THRESHOLD: float = 0.75

    # Ranking formula weights
    RANKING_WEIGHT_CONFIDENCE: float = 1.0
    RANKING_WEIGHT_SUPPORT: float = 0.8
    RANKING_WEIGHT_EVIDENCE: float = 0.7
    RANKING_WEIGHT_NOVELTY: float = 0.5
    RANKING_WEIGHT_FEASIBILITY: float = 0.6
    RANKING_WEIGHT_SCALABILITY: float = 0.4
    RANKING_WEIGHT_RISK_PENALTY: float = -0.9
    RANKING_WEIGHT_COST_PENALTY: float = -0.7

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

settings = Settings()
```

### Ranking Formula Engine

```python
# app/services/ranking/service.py
from app.core.config import settings

class RankingService:
    """Configurable ranking engine."""

    def __init__(self):
        self.weights = {
            "confidence": settings.RANKING_WEIGHT_CONFIDENCE,
            "support_count": settings.RANKING_WEIGHT_SUPPORT,
            "evidence_quality": settings.RANKING_WEIGHT_EVIDENCE,
            "novelty": settings.RANKING_WEIGHT_NOVELTY,
            "feasibility": settings.RANKING_WEIGHT_FEASIBILITY,
            "scalability": settings.RANKING_WEIGHT_SCALABILITY,
            "risk_penalty": settings.RANKING_WEIGHT_RISK_PENALTY,
            "cost_penalty": settings.RANKING_WEIGHT_COST_PENALTY,
        }

    def calculate_score(self, idea: dict) -> float:
        """Calculate final score using weighted formula."""
        score = 0.0

        score += idea.get("confidence", 0) * self.weights["confidence"]
        score += len(idea.get("evidence", [])) * self.weights["evidence_quality"]
        score += len(idea.get("advantages", [])) * 0.1  # support count
        score -= len(idea.get("risks", [])) * abs(self.weights["risk_penalty"])
        score -= len(idea.get("required_resources", [])) * abs(self.weights["cost_penalty"])

        return round(score, 2)

    def update_weights(self, new_weights: dict):
        """Allow dynamic weight changes via config."""
        self.weights.update(new_weights)
```

---

## 15. Error Handling & Observability

### Structured Logging

```python
# app/core/logging.py
from loguru import logger
import sys
from app.core.config import settings

def setup_logging():
    """Configure structured logging."""
    logger.remove()

    # Console logging
    logger.add(
        sys.stdout,
        format=settings.LOG_FORMAT,
        level=settings.LOG_LEVEL,
        colorize=True,
    )

    # File logging with rotation
    logger.add(
        "logs/ade_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        format=settings.LOG_FORMAT,
        level="DEBUG",
    )

    # Error-only log
    logger.add(
        "logs/errors_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="90 days",
        level="ERROR",
        backtrace=True,
        diagnose=True,
    )

    return logger
```

### Error Handling Strategy

```python
# app/api/errors.py
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

class ADEError(Exception):
    """Base exception for ADE."""
    def __init__(self, message: str, code: str, status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code

class LLMTimeoutError(ADEError):
    def __init__(self, provider: str, timeout: int):
        super().__init__(
            message=f"LLM provider '{provider}' timed out after {timeout}s",
            code="LLM_TIMEOUT",
            status_code=504,
        )

class AgentError(ADEError):
    def __init__(self, agent_id: str, reason: str):
        super().__init__(
            message=f"Agent '{agent_id}' failed: {reason}",
            code="AGENT_ERROR",
            status_code=500,
        )

class SessionNotFoundError(ADEError):
    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session '{session_id}' not found",
            code="SESSION_NOT_FOUND",
            status_code=404,
        )

# Global exception handler
@app.exception_handler(ADEError)
async def ade_error_handler(request: Request, exc: ADEError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "timestamp": datetime.utcnow().isoformat(),
                "path": request.url.path,
            }
        },
    )
```

### Health Check & Monitoring

```python
# app/api/routers/health.py
from fastapi import APIRouter
from app.db.session import check_db_health
from app.services.memory.session_memory import check_redis_health
from app.services.memory.vector_memory import check_qdrant_health
from app.services.llm import check_llm_health

router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "ok", "version": settings.VERSION}

@router.get("/health/ready")
async def readiness_check():
    services = {
        "database": await check_db_health(),
        "redis": await check_redis_health(),
        "qdrant": await check_qdrant_health(),
    }

    all_healthy = all(s["status"] == "healthy" for s in services.values())

    return {
        "status": "ready" if all_healthy else "degraded",
        "services": services,
    }

@router.get("/health/llm")
async def llm_health():
    providers = ["openai", "anthropic", "gemini", "ollama", "lm_studio"]
    results = {}

    for provider in providers:
        try:
            results[provider] = await check_llm_health(provider)
        except Exception as e:
            results[provider] = {"status": "unhealthy", "error": str(e)}

    return {"status": "ok", "providers": results}
```

---

## 16. Roadmap & Plan

### Fase 1 — Foundation (MVP)

> **Target: 2–3 minggu**

| # | Task | Status | Detail |
|---|---|---|---|
| 1.1 | Setup project structure | 🔜 | FastAPI app dengan folder structure lengkap |
| 1.2 | Docker Compose | 🔜 | postgres + redis + qdrant + api |
| 1.3 | Database models | 🔜 | SQLAlchemy models + Alembic migration |
| 1.4 | Pydantic domain models | 🔜 | Semua model: Session, Idea, Agent, dll |
| 1.5 | LLM Provider base | 🔜 | Abstract class + OpenAI provider |
| 1.6 | REST API: Sessions CRUD | 🔜 | Create, list, get, delete session |
| 1.7 | LangGraph pipeline linear | 🔜 | Graph dengan node linear (belum ada looping) |
| 1.8 | WebSocket basic | 🔜 | Koneksi + broadcast event |
| 1.9 | Health check endpoints | 🔜 | All services health |

**Deliverable:** Bisa bikin session, pipeline jalan linear, hasil keluar via REST + WebSocket.

---

### Fase 2 — Agent System

> **Target: 2–3 minggu**

| # | Task | Status | Detail |
|---|---|---|---|
| 2.1 | Agent registry | 🔜 | Daftar agent + konfigurasi |
| 2.2 | Agent manager | 🔜 | Lifecycle: panggil, parallel, status |
| 2.3 | System prompt library | 🔜 | Prompt template per agent role |
| 2.4 | Idea generation parallel | 🔜 | Semua agent generate ideas simultan |
| 2.5 | Cross review system | 🔜 | Agent review ide agent lain |
| 2.6 | Reflection agent | 🔜 | Blind spot detection + looping |
| 2.7 | More LLM providers | 🔜 | Anthropic, Gemini, Ollama, LM Studio |
| 2.8 | Per-agent provider config | 🔜 | Setiap agent bisa pakai model beda |
    
**Deliverable:** Multi-agent dengan multiple provider, cross review, reflection.

---

### Fase 3 — Intelligence Pipeline

> **Target: 2–3 minggu**

| # | Task | Status | Detail |
|---|---|---|---|
| 3.1 | Idea Normalizer | 🔜 | Standardisasi format ide |
| 3.2 | Duplicate Detector | 🔜 | Vector similarity + keyword matching |
| 3.3 | Idea Clustering (LLM) | 🔜 | LLM-based thematic grouping |
| 3.4 | Idea Ranking engine | 🔜 | Configurable weighted formula |
| 3.5 | Idea Fusion | 🔜 | Combine multiple ideas → new solution |
| 3.6 | Consensus Builder | 🔜 | Build candidate solutions |
| 3.7 | Judge system | 🔜 | Evaluate & select best solution |
| 3.8 | Final Output formatter | 🔜 | Executive summary + detail |

**Deliverable:** Full pipeline dari problem → final output.

---

### Fase 4 — Memory & Persistence

> **Target: 1–2 minggu**

| # | Task | Status | Detail |
|---|---|---|---|
| 4.1 | Session memory (Redis) | 🔜 | State management via Redis |
| 4.2 | Idea vector embedding | 🔜 | Store embeddings in Qdrant |
| 4.3 | Long-term memory | 🔜 | Simpan keputusan penting ke Qdrant |
| 4.4 | History & replay data | 🔜 | Semua event tersimpan untuk replay |
| 4.5 | Vector search for ideas | 🔜 | Semantic search across sessions |

**Deliverable:** Semua data persist, bisa di-replay, ada long-term memory.

---

### Fase 5 — Advanced Features

> **Target: 2–4 minggu**

| # | Task | Status | Detail |
|---|---|---|---|
| 5.1 | Graph-based workflow looping | 🔜 | Reflection → Cross Review loop |
| 5.2 | Custom agent registration API | 🔜 | User bisa register agent sendiri |
| 5.3 | Dynamic config via API | 🔜 | Ranking weights, agent params runtime |
| 5.4 | Rate limiting & auth | 🔜 | API key validation, rate limiting |
| 5.5 | Performance optimization | 🔜 | Caching, connection pooling, query opt |
| 5.6 | Prometheus metrics | 🔜 | Request count, latency, error rate |
| 5.7 | Unit & integration tests | 🔜 | Pytest coverage > 80% |

**Deliverable:** Production-ready backend dengan observability penuh.
---

> **End of Document** — AI Deliberation Engine (ADE) Backend Design Document v1
