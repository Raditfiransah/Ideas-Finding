# ADE — AI Deliberation Engine

**Multi-agent LLM deliberation system** yang menggunakan 18 AI agents untuk menganalisis, mendebat, dan menghasilkan solusi terbaik dari suatu permasalahan secara kolaboratif.

## Arsitektur

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                       │
│                  Port 3000  |  WebSocket / REST                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                    Backend API (FastAPI)                         │
│                   Port 8000  |  Port 8765 (dev)                 │
│                                                                  │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
│  │  REST API   │  │   WebSocket  │  │   Prometheus Metrics    │  │
│  │  36+ paths  │  │   Broadcast  │  │   /metrics              │  │
│  └──────┬──────┘  └──────┬───────┘  └────────────────────────┘  │
│         │                │                                       │
│  ┌──────▼────────────────▼──────────────────────────────────┐   │
│  │              LangGraph Pipeline                            │   │
│  │  18 Expert Agents → Idea Gen → Normalize → Dedup →        │   │
│  │  Cluster → Rank → Cross-Review → Reflect → Fuse →         │   │
│  │  Consensus → Judge → Final Output                          │   │
│  └──────────────────────────┬────────────────────────────────┘   │
│                             │                                    │
│  ┌──────────────────────────▼────────────────────────────────┐   │
│  │           Memory & Persistence Layer                       │   │
│  │  Redis (Session Store) | Qdrant (Vector DB) | PostgreSQL   │   │
│  │  EmbeddingService | MemoryService | SnapshotService        │   │
│  └───────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

### Fitur Utama

- **18 AI Expert Agents** — analyst, engineer, researcher, critic, security, economist, creative, skeptic, product_manager, ux_expert, data_scientist, ml_engineer, devops, legal, ethics, reflection, consensus_builder, judge
- **Multi-LLM Provider** — OpenAI, Anthropic, Gemini, Ollama (local), LM Studio (local), Custom OpenAI-compatible — setiap agent bisa pakai provider berbeda
- **Deliberation Pipeline** — 13 tahap: Problem Understanding → Task Decomposition → Idea Generation → Normalization → Deduplication → Clustering → Ranking → Cross-Review → Reflection → Fusion → Consensus → Judging → Final Output
- **Reflection Loop** — Pipeline bisa mengulang sampai 3 iterasi berdasarkan hasil refleksi
- **Real-time WebSocket** — Semua event deliberation di-broadcast ke frontend
- **Persistent Memory** — Redis-backed session store + Qdrant vector search + PostgreSQL
- **Snapshot & Replay** — Setiap tahap pipeline di-snapshot untuk replay dan diff comparison
- **Rate Limiting + RBAC** — Sliding window rate limiter + admin/user API key roles
- **Prometheus Metrics** — Session count, idea count, agent calls, pipeline duration
- **Mock Fallback** — Semua external service (LLM, Redis, Qdrant) punya in-memory fallback — app tetap jalan tanpa infrastructure

---

## Cara Menjalankan Sistem

### Prasyarat

- **Python 3.12+**
- **Docker Desktop** (untuk Redis, Qdrant, PostgreSQL — opsional, app bisa fallback ke in-memory)
- **Ollama** atau **LM Studio** (untuk LLM lokal — opsional, app bisa fallback ke mock)

### 1. Clone & Setup Environment

```bash
# Clone repositori
git clone <repo-url>
cd Discussion-Agent

# Copy .env
cp .env.example .env   # atau edit .env yang sudah ada
```

### 2. Konfigurasi .env

Edit `.env` sesuai kebutuhan:

```ini
# ── LLM Provider ──
LLM_DEFAULT_PROVIDER=openai        # openai | anthropic | gemini | ollama | lm_studio | custom

# OpenAI (commented = mock fallback)
OPENAI_API_KEY=sk-...              # isi atau biarkan None → mock

# Ollama (local)
# OLLAMA_BASE_URL=http://localhost:11434/v1
# OLLAMA_MODEL=llama3.2

# LM Studio (local)
# LM_STUDIO_BASE_URL=http://localhost:1234/v1
# LM_STUDIO_MODEL=local-model

# ── Security (opsional) ──
API_KEY_ENABLED=false
RATE_LIMIT_ENABLED=false
```

**Tanpa API key:** Semua LLM call bakal fallback ke mock data — pipeline tetap jalan penuh, cuma pakai ide-ide contoh.

### 3. Jalankan Mode Development (langsung, tanpa Docker)

```bash
cd backend

# Buat virtual environment
python -m venv venv
.\venv\Scripts\activate    # Windows
# source venv/bin/activate # Linux/Mac

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt   # untuk testing

# Jalankan server
uvicorn app.main:app --reload --port 8765
```

App akan jalan di `http://localhost:8765`
- API Docs: `http://localhost:8765/docs`
- Health Check: `http://localhost:8765/api/v1/health`

### 4. Jalankan dengan Docker (full infrastructure)

```bash
docker compose up --build
```

Ini akan menjalankan:
| Service | Port | Keterangan |
|---------|------|------------|
| **ADE API** | `8000` | FastAPI backend |
| **PostgreSQL** | `5432` | Database (perlu migration) |
| **Redis** | `6379` | Session store |
| **Qdrant** | `6333/6334` | Vector DB |

> **Catatan:** Docker mode belum include database migration. Untuk production, jalankan:
> ```bash
> cd backend
> alembic upgrade head
> ```

### 5. Jalankan dengan Local LLM (Ollama)

```bash
# 1. Install & start Ollama
#    https://ollama.com
#    (jalan di host, listen di localhost:11434)

# 2. Pull model
ollama pull llama3.2

# 3. Di .env, set:
LLM_DEFAULT_PROVIDER=ollama

# 4. Start backend
cd backend && uvicorn app.main:app --reload --port 8765
```

Untuk akses dari Docker container ke Ollama di host:
```yaml
# docker-compose.yml — tambah di service.api.environment:
OLLAMA_BASE_URL=http://host.docker.internal:11434/v1
```

### 6. Menjalankan Test

```bash
cd backend

# Semua test (unit + integration)
pytest -v

# Test spesifik
pytest tests/test_api_sessions.py -v
pytest tests/test_agent_registry.py -v
pytest tests/test_security.py -v
```

**83 tests passing** (42 unit + 41 integration), 1 skipped.

### 7. Coba API

```bash
# Health check
curl http://localhost:8765/api/v1/health

# Buat session deliberation
curl -X POST http://localhost:8765/api/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_prompt": "Bagaimana cara mengurangi sampah plastik di laut?"}'

# Lihat hasil (ambil session_id dari response di atas)
curl http://localhost:8765/api/v1/sessions/{session_id}

# Start deliberation
curl -X POST http://localhost:8765/api/v1/sessions/{session_id}/start

# Cek status
curl http://localhost:8765/api/v1/sessions/{session_id}

# Lihat ideas
curl http://localhost:8765/api/v1/sessions/{session_id}/ideas

# Metrics
curl http://localhost:8765/metrics
```

---

## Struktur Proyek

```
backend/
├── app/
│   ├── api/
│   │   ├── routers/          # REST API (sessions, agents, ideas, history, memories, config, health)
│   │   └── websocket/        # WebSocket handler
│   ├── core/                 # Config, security, exceptions, logging, metrics, deps (DI)
│   ├── db/
│   │   └── models/           # SQLAlchemy ORM models
│   ├── models/               # Pydantic schemas
│   ├── services/
│   │   ├── agent/            # Agent Registry, Agent Manager
│   │   ├── cache/            # RedisManager, SessionStore
│   │   ├── history/          # SnapshotService, DiffService
│   │   ├── llm/              # 6 LLM providers + factory + embedding service
│   │   ├── memory/           # MemoryService, MemoryConsolidator
│   │   ├── orchestrator/     # LangGraph pipeline (13 nodes, graph, runner)
│   │   ├── pipeline/         # Normalizer, Deduplicator, Clustering, Ranking, Fusion, Consensus, Judge, OutputFormatter
│   │   └── vector/           # QdrantManager, CollectionManager, SemanticSearch
│   └── main.py               # FastAPI entry point
├── tests/                    # 84 tests
├── alembic.ini               # Database migration config (perlu generate migration)
├── Dockerfile
└── requirements.txt

frontend/
├── src/                      # Next.js frontend
├── package.json
└── README.md

docker-compose.yml            # PostgreSQL + Redis + Qdrant + API
```

---

## API Endpoints (36 paths)

| Prefix | Endpoints |
|--------|-----------|
| `GET /api/v1/health` | `health`, `readiness`, `/` |
| `POST/GET /api/v1/sessions` | CRUD + start/pause/resume/cancel + snapshots/replay/compare |
| `GET/POST /api/v1/sessions/{id}/ideas` | List, search ideas |
| `GET/POST/DELETE /api/v1/sessions/{id}/memories` | CRUD + search/consolidate/context |
| `GET /api/v1/history` | List, get, timeline |
| `GET/POST/PUT/DELETE /api/v1/agents` | CRUD + custom + reset |
| `GET /api/v1/config` | App configuration |
| `GET /metrics` | Prometheus metrics |

---

## Environment Variables (Lengkap)

Lihat `.env` untuk daftar lengkap. Setting utama yang perlu disesuaikan:

| Variable | Default | Keterangan |
|----------|---------|------------|
| `LLM_DEFAULT_PROVIDER` | `openai` | Provider default untuk pipeline |
| `DATABASE_URL` | postgresql async | Untuk session storage |
| `REDIS_URL` | `redis://localhost:6379/0` | Caching & session store |
| `QDRANT_HOST` | `localhost` | Vector DB untuk semantic search |
| `API_KEY_ENABLED` | `false` | Aktifkan API key auth |
| `RATE_LIMIT_ENABLED` | `false` | Aktifkan rate limiting |
| `METRICS_ENABLED` | `true` | Aktifkan Prometheus /metrics |

---

## Troubleshooting

**App jalan tapi semua ide pake mock data?**
→ Set `OPENAI_API_KEY` atau provider key lain di `.env`. Tanpa key, semua LLM call fallback ke mock.

**Redis connection refused?**
→ App tetap jalan dengan in-memory fallback. Matikan Redis atau install Redis Desktop.

**Qdrant connection refused?**
→ App tetap jalan dengan in-memory vector store. Fallback cosine similarity dihitung lokal.

**Database error?**
→ App tidak require PostgreSQL untuk operasi dasar (session store pake Redis/in-memory). PostgreSQL hanya untuk persistent ORM.

---

## Lisensi

MIT
