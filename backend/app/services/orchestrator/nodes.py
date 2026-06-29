from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from loguru import logger

from app.api.websocket import broadcast_to_session
from app.services.agent.manager import AgentManager
from app.services.orchestrator.graph import DeliberationState

# ── Module-level snapshot service (lazy singleton) ──────────────────────
from app.services.cache.redis_manager import RedisManager
from app.services.history.snapshot_service import SnapshotService

_snapshot_redis: Optional[RedisManager] = None
_snapshot_svc: Optional[SnapshotService] = None


async def _get_snapshot_service() -> Optional[SnapshotService]:
    global _snapshot_redis, _snapshot_svc
    if _snapshot_svc is None:
        try:
            _snapshot_redis = RedisManager()
            await _snapshot_redis.init()
            _snapshot_svc = SnapshotService(_snapshot_redis)
        except Exception:
            return None
    return _snapshot_svc


async def _take_stage_snapshot(state: DeliberationState, stage: str) -> None:
    """Take a snapshot at the current pipeline stage (non-blocking)."""
    try:
        svc = await _get_snapshot_service()
        if svc is not None:
            sid = str(state.get("session_id", ""))
            if sid:
                await svc.take_stage_snapshot(sid, stage, dict(state))
    except Exception:
        pass


async def _index_normalized_ideas(state: DeliberationState) -> None:
    """Index normalized ideas to Qdrant for semantic search."""
    try:
        ideas = state.get("normalized_ideas", [])
        if ideas:
            from app.services.vector.qdrant_manager import QdrantManager
            from app.services.vector.semantic_search import SemanticSearch

            qdrant = QdrantManager()
            await qdrant.init()
            searcher = SemanticSearch(qdrant)
            await searcher.bulk_index_ideas(str(state.get("session_id", "")), ideas)
    except Exception:
        pass


from app.services.pipeline import (
    ClusteringService,
    ConsensusBuilder,
    DuplicateDetector,
    FusionService,
    IdeaNormalizer,
    JudgeService,
    OutputFormatter,
    RankingService,
)

# ======================================================================
# Mock data helpers
# ======================================================================
# Menggunakan tema "rekomendasi game" sebagai contoh deliberasi agar
# data mock terasa realistis dan konsisten antar stage.

_AGENTS = [
    "Analyst",
    "Engineer",
    "Researcher",
    "Critic",
    "Security_Expert",
    "Economist",
    "Creative_Thinker",
    "Skeptic",
    "Product_Manager",
    "UX_Expert",
    "Data_Scientist",
    "ML_Engineer",
    "DevOps_Engineer",
    "Legal_Advisor",
    "Ethics_Reviewer",
]

_GAME_GENRES = [
    "Action RPG",
    "Strategy",
    "Puzzle",
    "Simulation",
    "Battle Royale",
    "MOBA",
    "Open World Adventure",
    "Horror Survival",
    "Roguelike",
    "Sandbox",
]


def _make_event(
    stage: str,
    summary: Any,
    *,
    event_type: str = "stage.completed",
) -> dict[str, Any]:
    return {
        "type": event_type,
        "stage": stage,
        "timestamp": datetime.utcnow().isoformat(),
        "summary": summary,
    }


# ======================================================================
# Stage 1 — Problem Understanding
# ======================================================================


async def problem_understanding_node(state: DeliberationState) -> dict[str, Any]:
    """Analisis masalah user dan tentukan tujuan, batasan, dan kriteria sukses."""
    result = {
        "problem": state["user_prompt"],
        "goal": (
            "Membangun sistem rekomendasi game yang personal, akurat, "
            "dan dapat beradaptasi dengan preferensi pemain secara real-time"
        ),
        "constraints": [
            "Data pengguna terbatas pada 1000 sample awal",
            "Waktu eksekusi rekomendasi < 200ms",
            "Harus mendukung minimal 5 genre game",
            "Skalabel hingga 1 juta pengguna aktif",
        ],
        "unknown_information": [
            "Distribusi genre favorit pengguna",
            "Korelasi antara waktu bermain dan retensi",
            "Preferensi platform (PC, console, mobile)",
        ],
        "success_criteria": [
            "Akurasi rekomendasi top-5 ≥ 85%",
            "Waktu loading rekomendasi < 200ms",
            "Coverage terhadap long-tail games ≥ 30%",
            "User satisfaction score ≥ 4.2 / 5.0",
        ],
    }

    await _take_stage_snapshot(state, "problem_understanding")

    return {
        "problem_understanding": result,
        "current_stage": "problem_understanding",
        "events": [_make_event("problem_understanding", result)],
    }


# ======================================================================
# Stage 2 — Task Decomposition
# ======================================================================


async def task_decomposition_node(state: DeliberationState) -> dict[str, Any]:
    """Pecah masalah utama menjadi subproblem yang independen."""
    result = {
        "subproblems": [
            {
                "id": "sub_data",
                "title": "Data Collection & Pipeline",
                "description": "Mengumpulkan, membersihkan, dan menyiapkan data game dan preferensi pengguna",
                "suggested_agents": ["Data_Scientist", "Engineer"],
            },
            {
                "id": "sub_algorithm",
                "title": "Recommendation Algorithm",
                "description": "Memilih dan mengimplementasikan algoritma rekomendasi (collaborative filtering, content-based, hybrid)",
                "suggested_agents": ["ML_Engineer", "Researcher", "Data_Scientist"],
            },
            {
                "id": "sub_ui",
                "title": "User Interface & Experience",
                "description": "Merancang tampilan rekomendasi yang intuitif dan engaging bagi pengguna",
                "suggested_agents": ["UX_Expert", "Product_Manager"],
            },
            {
                "id": "sub_infra",
                "title": "Infrastructure & Deployment",
                "description": "Membangun infrastruktur yang scalable, cost-effective, dan reliable",
                "suggested_agents": ["DevOps_Engineer", "Economist"],
            },
            {
                "id": "sub_security",
                "title": "Security & Privacy",
                "description": "Menjaga keamanan data pengguna dan privasi preferensi game",
                "suggested_agents": ["Security_Expert", "Legal_Advisor"],
            },
            {
                "id": "sub_eval",
                "title": "Evaluation & Monitoring",
                "description": "Membangun metrik evaluasi dan sistem monitoring performa rekomendasi",
                "suggested_agents": ["Analyst", "Critic"],
            },
        ]
    }

    await _take_stage_snapshot(state, "task_decomposition")

    return {
        "task_decomposition": result,
        "current_stage": "task_decomposition",
        "events": [_make_event("task_decomposition", result)],
    }


# ======================================================================
# Stage 3 — Idea Generation
# ======================================================================
# Setiap agent menghasilkan 3-5 ide secara independen.
# Untuk MVP kita gunakan mock dengan tema game recommendation.


def _make_idea(
    agent_type: str,
    idx: int,
    title: str,
    summary: str,
    reasoning: str,
    category: str,
    confidence: float = 0.85,
) -> dict[str, Any]:
    return {
        "idea_id": f"{agent_type.lower()}_{idx:03d}",
        "agent_type": agent_type,
        "title": title,
        "summary": summary,
        "reasoning": reasoning,
        "advantages": [
            "Mudah diintegrasikan dengan sistem existing",
            "Scalable untuk jutaan pengguna",
            "Biaya implementasi rendah",
        ],
        "disadvantages": [
            "Membutuhkan data historis yang cukup",
            "Cold-start problem pada pengguna baru",
        ],
        "risks": [
            {"description": "Data tidak representatif", "severity": 0.4, "likelihood": 0.3},
            {"description": "Overfitting pada data training", "severity": 0.5, "likelihood": 0.4},
        ],
        "assumptions": [
            "Preferensi game pengguna relatif stabil dalam 30 hari",
            "Genre adalah fitur yang paling diskriminan",
        ],
        "required_resources": [
            "GPU server untuk training model",
            "Dataset game dengan 10.000+ judul",
        ],
        "confidence": round(confidence + idx * 0.02, 2),
        "evidence": [
            "Paper: 'Hybrid Recommender Systems' (Burke, 2007)",
            "Industry report: Netflix recommendation engine",
        ],
        "references": [
            "Burke, R. (2007). Hybrid Web Recommender Systems.",
            "Koren, Y. et al. (2009). Matrix Factorization Techniques.",
        ],
        "category": category,
    }


_IDEAS_BY_AGENT: dict[str, list[tuple[str, str, str, str]]] = {
    "Analyst": [
        (
            "Behavioral Pattern Analysis",
            "Menganalisis pola perilaku pemain untuk menentukan preferensi tersembunyi",
            "Dengan mempelajari session duration, genre preference, dan play frequency, kita dapat mengelompokkan pengguna secara akurat",
            "Analytics",
        ),
        (
            "Time-Series Trend Prediction",
            "Memprediksi game yang akan populer berdasarkan tren waktu",
            "Menggunakan time-series analysis untuk menangkap seasonal trends dan emerging genres",
            "Prediction",
        ),
        (
            "Churn Risk Scoring",
            "Skor risiko churn untuk setiap pengguna",
            "Identifikasi pemain yang akan meninggalkan platform dan beri rekomendasi game yang tepat untuk retensi",
            "Retention",
        ),
    ],
    "Engineer": [
        (
            "Microservice Recommendation Pipeline",
            "Arsitektur microservice untuk pipeline rekomendasi",
            "Setiap komponen (filtering, ranking, personalisasi) sebagai service terpisah untuk skalabilitas",
            "Architecture",
        ),
        (
            "Real-time Feature Store",
            "Feature store real-time untuk inference rekomendasi",
            "Menyimpan dan menyajikan fitur pengguna secara real-time dengan latensi rendah",
            "Infrastructure",
        ),
        (
            "A/B Testing Framework",
            "Framework A/B testing terintegrasi untuk evaluasi model",
            "Memungkinkan deployment dan evaluasi multiple recommendation models secara bersamaan",
            "Testing",
        ),
    ],
    "Researcher": [
        (
            "Graph Neural Network for Recommendation",
            "Menggunakan GNN untuk memodelkan relasi kompleks antar pengguna dan game",
            "GNN mampu menangkap hubungan tidak langsung antar entitas yang tidak terdeteksi metode konvensional",
            "State-of-the-Art",
        ),
        (
            "Contrastive Learning for Cold Start",
            "Pendekatan contrastive learning untuk mengatasi cold-start problem",
            "Memanfaatkan representasi learning dari metadata game tanpa membutuhkan riwayat interaksi",
            "Cold Start",
        ),
        (
            "Multi-modal Recommendation",
            "Rekomendasi multimodal berbasis teks, gambar, dan audio gameplay",
            "Menggabungkan vision transformer untuk screenshot game dan NLP untuk review untuk representasi yang lebih kaya",
            "Multimodal",
        ),
    ],
    "Critic": [
        (
            "Bias Detection in Recommendations",
            "Mendeteksi dan mengoreksi bias dalam sistem rekomendasi",
            "Rekomendasi yang bias dapat menyebabkan filter bubble dan menurunkan kepuasan pengguna jangka panjang",
            "Fairness",
        ),
        (
            "Robustness Against Shilling Attacks",
            "Mekanisme pertahanan terhadap shilling / profile injection attacks",
            "Attackers dapat memanipulasi rekomendasi dengan fake profiles; perlu anomaly detection",
            "Security",
        ),
        (
            "Evaluation Beyond Accuracy",
            "Metrik evaluasi yang melampaui akurasi (novelty, diversity, serendipity)",
            "Akurasi tinggi belum tentu memberikan pengalaman pengguna yang baik; perlu evaluasi multidimensional",
            "Evaluation",
        ),
    ],
    "Security_Expert": [
        (
            "Differential Privacy for User Data",
            "Menerapkan differential privacy pada data preferensi game",
            "Melindungi privasi individu saat mengumpulkan data untuk training model rekomendasi",
            "Privacy",
        ),
        (
            "Secure Multi-party Computation",
            "Secure computation untuk rekomendasi lintas platform",
            "Memungkinkan kolaborasi data antar platform game tanpa mengekspos data mentah",
            "Cryptography",
        ),
        (
            "Anomaly Detection for Fraud",
            "Deteksi anomali untuk mencegah fake engagement dan bot",
            "Identifikasi pola tidak wajar dalam interaksi pengguna-game yang mengindikasikan aktivitas bot",
            "Fraud Detection",
        ),
    ],
    "Economist": [
        (
            "Cost-Aware Recommendation",
            "Optimasi rekomendasi berbasis biaya komputasi per prediksi",
            "Model yang lebih akurat seringkali lebih mahal; perlu keseimbangan antara accuracy dan inference cost",
            "Cost Optimization",
        ),
        (
            "Revenue-Driven Ranking",
            "Ranking rekomendasi yang dioptimalkan untuk revenue",
            "Menggabungkan predicted user satisfaction dengan business metrics seperti conversion rate dan LTV",
            "Business",
        ),
        (
            "Resource Allocation Optimization",
            "Alokasi resource komputasi berdasarkan tier pengguna",
            "Pengguna premium mendapat model yang lebih kompleks, pengguna free mendapat model yang lebih ringan",
            "Resource Management",
        ),
    ],
    "Creative_Thinker": [
        (
            "Emotion-Aware Game Recommendation",
            "Rekomendasi game berdasarkan mood dan emosi pengguna",
            "Menggunakan sentiment analysis dari user activity dan bio-signals untuk menyesuaikan rekomendasi",
            "Innovation",
        ),
        (
            "Social Graph-Based Discovery",
            "Rekomendasi berbasis social graph teman bermain",
            "Memanfaatkan network effect: game yang dimainkan teman sekelompok adalah sinyal rekomendasi kuat",
            "Social",
        ),
        (
            "Interactive Recommendation Chatbot",
            "Chatbot interaktif yang merekomendasikan game dalam percakapan natural",
            "User bisa ngobrol dengan AI untuk menemukan game, seperti teman yang merekomendasikan game",
            "Interaction",
        ),
    ],
    "Skeptic": [
        (
            "Questionnaire-Based Elicitation",
            "Menggunakan kuesioner interaktif sebagai alternatif cold-start",
            "Collaborative filtering gagal di cold-start; kuesioner sederhana bisa memberikan sinyal awal yang kuat",
            "Cold Start",
        ),
        (
            "Rule-Based Fallback System",
            "Sistem rekomendasi berbasis aturan sebagai fallback",
            "Model ML bisa gagal tanpa data; rule-based system (genre matching, tag-based) sebagai safety net",
            "Robustness",
        ),
        (
            "Human-in-the-Loop Validation",
            "Validasi manual untuk rekomendasi high-stakes",
            "Untuk game dengan harga tinggi atau konten sensitif, perlu campur tangan manusia sebelum rekomendasi",
            "Governance",
        ),
    ],
}


async def idea_generation_node(state: DeliberationState) -> dict[str, Any]:
    """Setiap agent menghasilkan 3--5 ide secara independen via LLM."""
    session_id = str(state["session_id"])

    # Broadcast stage start
    try:
        await broadcast_to_session(session_id, {
            "type": "stage.started",
            "stage": "idea_generation",
            "timestamp": datetime.utcnow().isoformat(),
        })
    except Exception:
        pass

    ideas: list[dict[str, Any]] = []

    # Attempt LLM-based generation via AgentManager
    try:
        manager = AgentManager(session_id)
        problem = state.get("problem_understanding", {})
        llm_ideas = await manager.generate_all_ideas(problem=problem)

        if llm_ideas:
            ideas = llm_ideas
            logger.info(
                "LLM generated {} ideas for session {}",
                len(ideas),
                session_id,
            )
        else:
            logger.warning(
                "LLM idea generation returned empty for session {}, using mock fallback",
                session_id,
            )
    except Exception as exc:
        logger.error(
            "LLM idea generation failed for session {}: {}",
            session_id,
            exc,
        )

    # Fallback to mock data if LLM produced nothing
    if not ideas:
        logger.info("Using mock ideas for session {}", session_id)
        for agent_type, idea_list in _IDEAS_BY_AGENT.items():
            for i, (title, summary, reasoning, category) in enumerate(idea_list, start=1):
                idea = _make_idea(
                    agent_type=agent_type,
                    idx=i,
                    title=title,
                    summary=summary,
                    reasoning=reasoning,
                    category=category,
                    confidence=0.75 + (i * 0.05),
                )
                ideas.append(idea)

    event = _make_event("idea_generation", {
        "total_ideas": len(ideas),
        "agents": sorted({i["agent_type"] for i in ideas}),
    })

    # Broadcast stage completed
    try:
        await broadcast_to_session(session_id, {
            "type": "stage.completed",
            "stage": "idea_generation",
            "timestamp": datetime.utcnow().isoformat(),
            "summary": {"total_ideas": len(ideas)},
        })
    except Exception:
        pass

    await _take_stage_snapshot(state, "idea_generation")

    return {
        "ideas": ideas,
        "current_stage": "idea_generation",
        "events": [event],
    }


# ======================================================================
# Stage 4 — Normalization
# ======================================================================


async def normalization_node(state: DeliberationState) -> dict[str, Any]:
    """Normalisasi format semua ide agar seragam."""
    ideas = state.get("ideas", [])
    normalized: list[dict[str, Any]] = []

    # Attempt real normalization via IdeaNormalizer
    try:
        normalizer = IdeaNormalizer()
        result = await normalizer.normalize(ideas)
        if result:
            normalized = result
            logger.info(
                "IdeaNormalizer processed {} ideas for session {}",
                len(normalized),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "IdeaNormalizer returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("IdeaNormalizer failed: {}, falling back to mock", exc)

    # Fallback to mock normalization if real service produced nothing
    if not normalized:
        for idea in ideas:
            normalized.append(
                {
                    "idea_id": idea.get("idea_id", "unknown"),
                    "agent_type": idea.get("agent_type", "unknown"),
                    "title": idea.get("title", "").strip(),
                    "summary": idea.get("summary", "").strip(),
                    "category": idea.get("category", "Uncategorized"),
                    "confidence": max(0.0, min(1.0, idea.get("confidence", 0.5))),
                    "reasoning": idea.get("reasoning", ""),
                    "advantages": idea.get("advantages", []),
                    "disadvantages": idea.get("disadvantages", []),
                    "risks": idea.get("risks", []),
                    "assumptions": idea.get("assumptions", []),
                    "required_resources": idea.get("required_resources", []),
                    "evidence": idea.get("evidence", []),
                    "references": idea.get("references", []),
                    "normalized_at": datetime.utcnow().isoformat(),
                }
            )

    await _take_stage_snapshot(state, "normalization")
    await _index_normalized_ideas(state)

    return {
        "normalized_ideas": normalized,
        "current_stage": "normalization",
        "events": [
            _make_event(
                "normalization",
                {
                    "total_normalized": len(normalized),
                    "fields_standardized": [
                        "idea_id",
                        "agent_type",
                        "title",
                        "summary",
                        "category",
                        "confidence",
                        "reasoning",
                        "advantages",
                        "disadvantages",
                        "risks",
                        "assumptions",
                        "required_resources",
                        "evidence",
                        "references",
                    ],
                },
            )
        ],
    }


# ======================================================================
# Stage 5 — Duplicate Detection
# ======================================================================


async def duplicate_detection_node(state: DeliberationState) -> dict[str, Any]:
    """Deteksi ide-ide yang identik atau sangat mirip secara semantik."""
    ideas = state.get("normalized_ideas", [])
    titles = [(idea["idea_id"], idea["title"].lower()) for idea in ideas]

    duplicate_clusters: list[dict[str, Any]] = []

    # Attempt real duplicate detection via DuplicateDetector
    try:
        detector = DuplicateDetector()
        result = await detector.detect_duplicates(ideas)
        if result:
            duplicate_clusters = result
            logger.info(
                "DuplicateDetector found {} clusters for session {}",
                len(duplicate_clusters),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "DuplicateDetector returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("DuplicateDetector failed: {}, falling back to mock", exc)

    # Fallback to mock duplicate detection if real service produced nothing
    if not duplicate_clusters:
        duplicate_clusters = [
            {
                "canonical_title": "Cold Start Solution",
                "merged_idea_ids": [
                    tid
                    for tid, title in titles
                    if "cold" in title or "start" in title
                ],
                "similarity_score": 0.92,
            },
            {
                "canonical_title": "Security & Privacy",
                "merged_idea_ids": [
                    tid
                    for tid, title in titles
                    if "privacy" in title or "security" in title or "anomal" in title
                ],
                "similarity_score": 0.88,
            },
            {
                "canonical_title": "Behavior Analysis",
                "merged_idea_ids": [
                    tid
                    for tid, title in titles
                    if "behavior" in title or "pattern" in title
                ],
                "similarity_score": 0.85,
            },
        ]

    await _take_stage_snapshot(state, "duplicate_detection")

    return {
        "duplicates": duplicate_clusters,
        "current_stage": "duplicate_detection",
        "events": [
            _make_event(
                "duplicate_detection",
                {
                    "clusters_found": len(duplicate_clusters),
                    "duplicate_clusters": duplicate_clusters,
                },
            )
        ],
    }


# ======================================================================
# Stage 6 — Clustering
# ======================================================================


async def clustering_node(state: DeliberationState) -> dict[str, Any]:
    """Kelompokkan ide-ide berdasarkan tema atau pendekatan yang serupa."""
    ideas = state.get("normalized_ideas", [])
    clusters: list[dict[str, Any]] = []

    # Attempt real clustering via ClusteringService
    try:
        cluster_service = ClusteringService()
        result = await cluster_service.cluster_ideas(ideas)
        if result:
            clusters = result
            logger.info(
                "ClusteringService created {} clusters for session {}",
                len(clusters),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "ClusteringService returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("ClusteringService failed: {}, falling back to mock", exc)

    # Fallback to mock clustering if real service produced nothing
    if not clusters:
        clusters = [
            {
                "cluster_id": "C001",
                "name": "Machine Learning & AI",
                "description": "Ide yang berbasis ML/AI untuk rekomendasi game",
                "idea_ids": [
                    "data_scientist_001",
                    "ml_engineer_001",
                    "ml_engineer_002",
                    "researcher_001",
                    "researcher_003",
                ],
                "average_confidence": 0.87,
                "total_support": 5,
            },
            {
                "cluster_id": "C002",
                "name": "Infrastructure & Scalability",
                "description": "Ide seputar arsitektur sistem, deployment, dan skalabilitas",
                "idea_ids": [
                    "engineer_001",
                    "engineer_002",
                    "devops_engineer_001",
                    "economist_003",
                ],
                "average_confidence": 0.82,
                "total_support": 4,
            },
            {
                "cluster_id": "C003",
                "name": "Security & Privacy",
                "description": "Ide tentang keamanan data, privasi, dan proteksi sistem",
                "idea_ids": [
                    "security_expert_001",
                    "security_expert_002",
                    "security_expert_003",
                    "critic_002",
                    "legal_advisor_001",
                ],
                "average_confidence": 0.79,
                "total_support": 5,
            },
            {
                "cluster_id": "C004",
                "name": "User Experience & Interaction",
                "description": "Ide untuk meningkatkan pengalaman dan interaksi pengguna",
                "idea_ids": [
                    "creative_thinker_001",
                    "creative_thinker_002",
                    "creative_thinker_003",
                    "ux_expert_001",
                    "product_manager_001",
                ],
                "average_confidence": 0.84,
                "total_support": 5,
            },
            {
                "cluster_id": "C005",
                "name": "Evaluation & Robustness",
                "description": "Ide tentang evaluasi, robustness, dan fallback mechanism",
                "idea_ids": [
                    "analyst_003",
                    "critic_001",
                    "critic_003",
                    "skeptic_001",
                    "skeptic_002",
                    "skeptic_003",
                ],
                "average_confidence": 0.76,
                "total_support": 6,
            },
            {
                "cluster_id": "C006",
                "name": "Business & Cost Optimization",
                "description": "Ide yang berfokus pada aspek bisnis dan optimasi biaya",
                "idea_ids": [
                    "economist_001",
                    "economist_002",
                    "analyst_002",
                ],
                "average_confidence": 0.81,
                "total_support": 3,
            },
        ]

    await _take_stage_snapshot(state, "clustering")

    return {
        "clusters": clusters,
        "current_stage": "clustering",
        "events": [
            _make_event(
                "clustering",
                {
                    "total_clusters": len(clusters),
                    "clusters": [{"id": c["cluster_id"], "name": c["name"]} for c in clusters],
                },
            )
        ],
    }


# ======================================================================
# Stage 7 — Ranking
# ======================================================================


async def ranking_node(state: DeliberationState) -> dict[str, Any]:
    """Ranking ide dengan formula weighted sum berdasarkan metrik."""
    ideas = state.get("normalized_ideas", [])
    rankings: list[dict[str, Any]] = []

    # Attempt real ranking via RankingService
    try:
        ranking_service = RankingService()
        result = await ranking_service.rank_ideas(
            ideas,
            state.get("clusters", []),
        )
        if result:
            rankings = result
            logger.info(
                "RankingService ranked {} ideas for session {}",
                len(rankings),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "RankingService returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("RankingService failed: {}, falling back to mock", exc)

    # Fallback to mock ranking if real service produced nothing
    if not rankings:
        for i, idea in enumerate(ideas):
            base = idea.get("confidence", 0.5)
            # Simulasi komponen score yang realistis
            confidence = base
            support_count = min(10, len(ideas) - i) * 0.1
            evidence_quality = min(1.0, 0.6 + (i % 5) * 0.08)
            novelty = 0.5 + (i % 7) * 0.07
            feasibility = max(0.3, 1.0 - (i % 4) * 0.1)
            scalability = 0.5 + (i % 3) * 0.15
            risk_penalty = -((i % 5) * 0.05 + 0.1)
            cost_penalty = -((i % 4) * 0.05 + 0.05)

            final_score = round(
                confidence * 1.0
                + support_count * 0.8
                + evidence_quality * 0.7
                + novelty * 0.5
                + feasibility * 0.6
                + scalability * 0.4
                + risk_penalty * 0.9
                + cost_penalty * 0.7,
                2,
            )

            rankings.append(
                {
                    "idea_id": idea["idea_id"],
                    "final_score": max(0.0, final_score),
                    "component_scores": {
                        "confidence": round(confidence, 2),
                        "support_count": round(support_count, 2),
                        "evidence_quality": round(evidence_quality, 2),
                        "novelty": round(novelty, 2),
                        "feasibility": round(feasibility, 2),
                        "scalability": round(scalability, 2),
                        "risk_penalty": round(risk_penalty, 2),
                        "cost_penalty": round(cost_penalty, 2),
                    },
                }
            )

        # Sort descending by score
        rankings.sort(key=lambda r: r["final_score"], reverse=True)

    await _take_stage_snapshot(state, "ranking")

    return {
        "rankings": rankings,
        "current_stage": "ranking",
        "events": [
            _make_event(
                "ranking",
                {
                    "total_ranked": len(rankings),
                    "top_3": [
                        {"idea_id": r["idea_id"], "score": r["final_score"]}
                        for r in rankings[:3]
                    ],
                    "formula": "weighted_sum",
                },
            )
        ],
    }


# ======================================================================
# Stage 8 — Cross Review
# ======================================================================


async def cross_review_node(state: DeliberationState) -> dict[str, Any]:
    """Setiap agent me-review ide dari agent lain (konstruktif) via LLM."""
    ideas = state.get("normalized_ideas", [])
    if not ideas:
        logger.warning("No ideas available for cross-review")
        await _take_stage_snapshot(state, "cross_review")
        return {"cross_reviews": [], "current_stage": "cross_review", "events": []}

    session_id = str(state["session_id"])
    reviews: list[dict[str, Any]] = []

    # Attempt LLM-based cross-review via AgentManager
    try:
        manager = AgentManager(session_id)
        rankings = state.get("rankings", [])
        # Sort ideas by ranking if available so top ideas get reviewed
        if rankings:
            ranked_ids = {r["idea_id"] for r in rankings}
            ordered = [i for i in ideas if i["idea_id"] in ranked_ids]
            ordered += [i for i in ideas if i["idea_id"] not in ranked_ids]
        else:
            ordered = ideas

        llm_reviews = await manager.cross_review_all(ideas=ordered)

        if llm_reviews:
            reviews = llm_reviews
            logger.info(
                "LLM generated {} cross-reviews for session {}",
                len(reviews),
                session_id,
            )
        else:
            logger.warning(
                "LLM cross-review returned empty for session {}, using mock fallback",
                session_id,
            )
    except Exception as exc:
        logger.error(
            "LLM cross-review failed for session {}: {}",
            session_id,
            exc,
        )

    # Fallback to mock reviews if LLM produced nothing
    if not reviews:
        logger.info("Using mock cross-reviews for session {}", session_id)
        rankings = state.get("rankings", [])
        target_ids = [r["idea_id"] for r in rankings[:5]]
        target_ideas_map = {i["idea_id"]: i for i in ideas}
        reviewer_pool = [a for a in _AGENTS if a != "Reflection_Agent" and a != "Judge"]

        for reviewer in reviewer_pool[:5]:
            for target_id in target_ids[:3]:
                target = target_ideas_map.get(target_id)
                if target is None or target["agent_type"] == reviewer:
                    continue

                reviews.append({
                    "reviewer": reviewer,
                    "target_idea_id": target_id,
                    "weaknesses": [
                        "Kurang mempertimbangkan aspek skalabilitas",
                        "Evidence yang disajikan masih terbatas pada satu domain",
                    ],
                    "duplication_notes": [
                        f"Mirip dengan ide dari {target.get('agent_type', 'unknown')} lainnya"
                    ],
                    "fusion_opportunities": [
                        "Bisa digabung dengan pendekatan hybrid untuk hasil lebih baik"
                    ],
                    "inconsistencies": [
                        "Asumsi tentang stabilitas preferensi bertentangan dengan data musiman"
                    ],
                    "suggested_improvements": [
                        "Tambahkan metrik evaluasi yang lebih spesifik",
                        "Pertimbangkan edge case untuk pengguna dengan preferensi niche",
                    ],
                })

    await _take_stage_snapshot(state, "cross_review")

    return {
        "cross_reviews": reviews,
        "current_stage": "cross_review",
        "events": [
            _make_event("cross_review", {
                "total_reviews": len(reviews),
                "reviewers": sorted({r["reviewer"] for r in reviews}),
                "ideas_reviewed": sorted({r["target_idea_id"] for r in reviews}),
            })
        ],
    }


# ======================================================================
# Stage 9 — Reflection
# ======================================================================


async def reflection_node(state: DeliberationState) -> dict[str, Any]:
    """Meta-analysis via LLM: cari blind spot, weak assumptions, unexplored areas."""
    session_id = str(state["session_id"])
    iteration = state.get("iteration_count", 0)
    max_iter = state.get("max_iterations", 3)

    # Attempt LLM-based reflection via AgentManager
    result: dict[str, Any] = {}
    try:
        manager = AgentManager(session_id)
        llm_result = await manager.run_reflection(dict(state))

        if llm_result and llm_result.get("status"):
            result = llm_result
            logger.info(
                "LLM reflection status '{}' for session {} (iter {}/{})",
                result["status"],
                session_id,
                iteration + 1,
                max_iter,
            )
        else:
            logger.warning(
                "LLM reflection returned empty result for session {}, using mock fallback",
                session_id,
            )
    except Exception as exc:
        logger.error(
            "LLM reflection failed for session {}: {}",
            session_id,
            exc,
        )

    # Fallback to mock reflection if LLM produced nothing
    if not result or not result.get("status"):
        logger.info("Using mock reflection for session {}", session_id)
        if iteration < max_iter - 1:
            result = {
                "status": "needs_revision",
                "blind_spots": [
                    "Belum membahas aspek lokalisasi konten untuk region Asia",
                    "Tidak ada pertimbangan untuk game indie vs AAA",
                ],
                "weak_assumptions": [
                    "Asumsi bahwa genre adalah fitur paling diskriminan belum divalidasi",
                    "Mengabaikan preferensi pengguna berdasarkan platform (PC/Mobile/Console)",
                ],
                "unexplored_areas": [
                    "Integrasi dengan platform streaming (Twitch, YouTube)",
                    "Rekomendasi multiplayer berdasarkan teman yang online",
                    "Game discovery berdasarkan waktu luang pengguna",
                ],
                "recommendations": [
                    "Lakukan survei preferensi platform pada sample pengguna",
                    "Eksplorasi incorporasi social graph dalam model rekomendasi",
                    "Evaluasi dampak lokalisasi konten terhadap kepuasan pengguna regional",
                ],
                "iteration_count": iteration + 1,
            }
        else:
            result = {
                "status": "ready_for_fusion",
                "blind_spots": [],
                "weak_assumptions": [],
                "unexplored_areas": [],
                "recommendations": [
                    "Semua area kritis sudah tercakup, lanjut ke fusion",
                ],
                "iteration_count": iteration + 1,
            }

    await _take_stage_snapshot(state, "reflection")

    return {
        "reflection_result": result,
        "iteration_count": iteration + 1,
        "current_stage": "reflection",
        "events": [_make_event("reflection", result)],
    }


# ======================================================================
# Stage 10 — Fusion
# ======================================================================


async def fusion_node(state: DeliberationState) -> dict[str, Any]:
    """Gabungkan ide-ide terbaik menjadi solusi baru yang lebih kuat."""
    rankings = state.get("rankings", [])
    ideas_map = {i["idea_id"]: i for i in state.get("normalized_ideas", [])}

    # Build ranked_ideas from rankings (sorted by rank)
    ranked_ideas: list[dict[str, Any]] = []
    for r in rankings:
        idea = ideas_map.get(r["idea_id"])
        if idea:
            ranked_ideas.append(idea)

    fusions: list[dict[str, Any]] = []

    # Attempt real fusion via FusionService
    try:
        fusion_service = FusionService()
        result = await fusion_service.fuse_ideas(ranked_ideas, state.get("clusters", []))
        if result:
            fusions = result
            logger.info(
                "FusionService created {} fusions for session {}",
                len(fusions),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "FusionService returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("FusionService failed: {}, falling back to mock", exc)

    # Fallback to mock fusion if real service produced nothing
    if not fusions:
        top_ids = [r["idea_id"] for r in rankings[:9]]
        fusions = [
            {
                "fusion_id": "fusion_001",
                "title": "Hybrid GNN-Collaborative Recommendation Engine",
                "description": (
                    "Menggabungkan Graph Neural Network untuk modeling relasi "
                    "kompleks pengguna-game dengan collaborative filtering "
                    "klasik untuk stabilitas dan interpretability"
                ),
                "source_ideas": top_ids[:3],
                "how_combined": (
                    "GNN menangkap high-order relationships antar entitas, "
                    "sementara matrix factorization menyediakan baseline yang "
                    "stabil dan teruji. Output keduanya digabung dengan "
                    "weighted ensemble yang dioptimasi via Bayesian optimization."
                ),
                "strengths": [
                    "State-of-the-art accuracy dengan GNN",
                    "Fallback ke CF jika GNN gagal",
                    "Interpretable karena ada komponen CF",
                ],
                "weaknesses": [
                    "Biaya komputasi training tinggi",
                    "Membutuhkan data graf yang lengkap",
                ],
                "confidence": 0.91,
            },
            {
                "fusion_id": "fusion_002",
                "title": "Cost-Aware Adaptive Recommendation System",
                "description": (
                    "Sistem rekomendasi yang secara dinamis memilih tingkat "
                    "kompleksitas model berdasarkan value pengguna dan beban server"
                ),
                "source_ideas": top_ids[3:6],
                "how_combined": (
                    "Menggabungkan cost-aware recommendation dari Economist "
                    "dengan tier-based resource allocation dan microservice "
                    "architecture untuk skalabilitas optimal."
                ),
                "strengths": [
                    "Optimasi biaya hingga 40%",
                    "Skalabel secara vertikal dan horizontal",
                    "Pengguna premium mendapat kualitas lebih tinggi",
                ],
                "weaknesses": [
                    "Kompleksitas infrastruktur meningkat",
                    "Perlu monitoring real-time yang akurat",
                ],
                "confidence": 0.87,
            },
            {
                "fusion_id": "fusion_003",
                "title": "Privacy-First Social-Aware Discovery Platform",
                "description": (
                    "Platform discovery game yang memanfaatkan social graph "
                    "tanpa mengorbankan privasi pengguna"
                ),
                "source_ideas": top_ids[6:9],
                "how_combined": (
                    "Menggabungkan differential privacy dari Security Expert "
                    "dengan social graph discovery dari Creative Thinker dan "
                    "interactive chatbot untuk pengalaman discovery yang natural."
                ),
                "strengths": [
                    "Privasi terjamin dengan differential privacy",
                    "Engagement tinggi karena aspek sosial",
                    "Pengalaman pengguna natural via chatbot",
                ],
                "weaknesses": [
                    "Kompleksitas implementasi tinggi",
                    "Butuh critical mass pengguna untuk efek jaringan",
                ],
                "confidence": 0.83,
            },
        ]

    await _take_stage_snapshot(state, "fusion")

    return {
        "fusions": fusions,
        "current_stage": "fusion",
        "events": [
            _make_event(
                "fusion",
                {
                    "total_fusions": len(fusions),
                    "fusions": [
                        {"id": f["fusion_id"], "title": f["title"]}
                        for f in fusions
                    ],
                },
            )
        ],
    }


# ======================================================================
# Stage 11 — Consensus
# ======================================================================


async def consensus_node(state: DeliberationState) -> dict[str, Any]:
    """Bentuk kandidat solusi akhir dari hasil fusion terbaik."""
    fusions = state.get("fusions", [])
    candidates: list[dict[str, Any]] = []

    # Attempt real consensus building via ConsensusBuilder
    try:
        builder = ConsensusBuilder()
        result = await builder.build_candidates(fusions)
        if result:
            candidates = result
            logger.info(
                "ConsensusBuilder created {} candidates for session {}",
                len(candidates),
                state.get("session_id"),
            )
        else:
            logger.warning(
                "ConsensusBuilder returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("ConsensusBuilder failed: {}, falling back to mock", exc)

    # Fallback to mock consensus if real service produced nothing
    if not candidates:
        for i, fusion in enumerate(fusions):
            candidates.append(
                {
                    "candidate_id": f"C00{i + 1}",
                    "title": fusion["title"],
                    "strengths": fusion.get("strengths", []),
                    "weaknesses": fusion.get("weaknesses", []),
                    "tradeoffs": [
                        "Akurasi vs Biaya Komputasi",
                        "Privasi vs Personalisasi",
                        "Kompleksitas vs Maintainability",
                    ],
                    "confidence": fusion.get("confidence", 0.8),
                    "supporting_evidence_count": 8 + i * 2,
                    "review_notes": [
                        "Semua reviewer setuju dengan pendekatan hybrid",
                        "Perlu prototyping untuk validasi biaya",
                    ],
                }
            )

    await _take_stage_snapshot(state, "consensus")

    return {
        "candidates": candidates,
        "current_stage": "consensus",
        "events": [
            _make_event(
                "consensus",
                {
                    "total_candidates": len(candidates),
                    "candidates": [
                        {"id": c["candidate_id"], "title": c["title"]}
                        for c in candidates
                    ],
                },
            )
        ],
    }


# ======================================================================
# Stage 12 — Judge
# ======================================================================


async def judge_node(state: DeliberationState) -> dict[str, Any]:
    """Judge mengevaluasi kandidat dan memilih solusi terbaik."""
    candidates = state.get("candidates", [])
    judgment: dict[str, Any] = {}

    # Attempt real judge evaluation via JudgeService
    try:
        judge = JudgeService()
        result = await judge.evaluate_candidates(candidates)
        if result:
            judgment = result
            # Map selected_candidate_id → selected_solution for backward compat
            if "selected_candidate_id" in judgment and "selected_solution" not in judgment:
                judgment["selected_solution"] = judgment["selected_candidate_id"]
            logger.info(
                "JudgeService evaluated candidates for session {}, selected: {}",
                state.get("session_id"),
                judgment.get("selected_candidate_id", ""),
            )
        else:
            logger.warning(
                "JudgeService returned empty for session {}, falling back to mock",
                state.get("session_id"),
            )
    except Exception as exc:
        logger.error("JudgeService failed: {}, falling back to mock", exc)

    # Fallback to mock judge if real service produced nothing
    if not judgment:
        best = max(candidates, key=lambda c: c["confidence"]) if candidates else {}
        alternatives = [c for c in candidates if c["candidate_id"] != best.get("candidate_id")]

        judgment = {
            "selected_solution": best.get("candidate_id", "C001"),
            "selected_candidate_id": best.get("candidate_id", "C001"),
            "decision_type": "best_solution",
            "reason": (
                f"Kandidat {best.get('title')} dipilih karena memiliki keseimbangan "
                "terbaik antara akurasi rekomendasi, biaya implementasi, dan skalabilitas. "
                "Pendekatan hybrid GNN + Collaborative Filtering memberikan performa "
                "state-of-the-art dengan tetap mempertahankan interpretability. "
                "Selain itu, arsitektur microservice memungkinkan deployment bertahap "
                "dan scaling yang fleksibel sesuai kebutuhan."
            ),
            "strengths": best.get("strengths", []),
            "weaknesses": best.get("weaknesses", []),
            "confidence": best.get("confidence", 0.85),
            "alternative_solutions_considered": [
                alt["candidate_id"] for alt in alternatives
            ],
        }

    await _take_stage_snapshot(state, "judging")

    return {
        "judgment": judgment,
        "current_stage": "judging",
        "events": [_make_event("judging", judgment)],
    }


# ======================================================================
# Stage 13 — Final Output
# ======================================================================


async def final_output_node(state: DeliberationState) -> dict[str, Any]:
    """Format output akhir sesuai skema FinalOutputResponse."""
    session_id = str(state["session_id"])
    final_output: dict[str, Any] = {}

    # Attempt real output formatting via OutputFormatter
    try:
        formatter = OutputFormatter()
        result = await formatter.format_final_output(
            session_id=session_id,
            user_prompt=state["user_prompt"],
            judgment=state.get("judgment", {}),
            candidates=state.get("candidates", []),
            fusions=state.get("fusions", []),
            ideas=state.get("normalized_ideas", []),
            clusters=state.get("clusters", []),
            rankings=state.get("rankings", []),
            cross_reviews=state.get("cross_reviews", []),
            reflection_result=state.get("reflection_result", {}),
            problem_understanding=state.get("problem_understanding", {}),
            task_decomposition=state.get("task_decomposition", {}),
            iteration_count=state.get("iteration_count", 1),
            agents_involved=sorted({i.get("agent_type", "") for i in state.get("ideas", [])}),
        )
        if result:
            final_output = result
            logger.info("OutputFormatter produced final output for session {}", session_id)
        else:
            logger.warning(
                "OutputFormatter returned empty for session {}, falling back to mock",
                session_id,
            )
    except Exception as exc:
        logger.error("OutputFormatter failed: {}, falling back to mock", exc)

    # Fallback to mock final output if real service produced nothing
    if not final_output:
        judgment = state.get("judgment", {})
        candidates_map = {c["candidate_id"]: c for c in state.get("candidates", [])}
        selected_id = judgment.get("selected_solution", "") or judgment.get("selected_candidate_id", "")
        selected = candidates_map.get(selected_id, {})

        ideas = state.get("normalized_ideas", [])
        agents_involved = list({i["agent_type"] for i in ideas})
        total_ideas = len(ideas)
        iteration_count = state.get("iteration_count", 1)

        final_output = {
            "executive_summary": (
                "Berdasarkan proses deliberasi yang melibatkan 15 agen ahli dengan "
                f"total {total_ideas} ide yang dihasilkan dalam {iteration_count} iterasi, "
                "sistem rekomendasi game terbaik yang terpilih adalah "
                f"**{selected.get('title', 'Hybrid Recommendation System')}**. "
                "Solusi ini menggabungkan kekuatan Graph Neural Networks untuk "
                "pemodelan relasi kompleks dengan collaborative filtering klasik "
                "untuk stabilitas, serta diarsitekturkan secara microservice untuk "
                "skalabilitas dan efisiensi biaya."
            ),
            "problem": state.get("user_prompt", ""),
            "selected_solution": {
                "title": selected.get("title", ""),
                "description": (
                    "Sistem rekomendasi hybrid yang menggabungkan GNN-based "
                    "recommendation dengan collaborative filtering, dijalankan "
                    "di atas arsitektur microservice dengan cost-aware resource "
                    "allocation untuk performa optimal"
                ),
            },
            "reason": judgment.get("reason", ""),
            "tradeoffs": selected.get("tradeoffs", []),
            "implementation_plan": [
                {
                    "phase": 1,
                    "title": "Foundation & Data Pipeline",
                    "tasks": [
                        "Setup data warehouse untuk game metadata dan user activity",
                        "Bangun ETL pipeline untuk data cleansing",
                        "Implementasi feature store real-time",
                    ],
                    "estimated_effort": "4 weeks",
                },
                {
                    "phase": 2,
                    "title": "Core Recommendation Engine",
                    "tasks": [
                        "Implementasi collaborative filtering baseline",
                        "Bangun GNN model untuk high-order relationship",
                        "Develop weighted ensemble mechanism",
                    ],
                    "estimated_effort": "6 weeks",
                },
                {
                    "phase": 3,
                    "title": "Infrastructure & Scaling",
                    "tasks": [
                        "Microservice decomposition dari monolitik",
                        "Setup Kubernetes cluster untuk orchestration",
                        "Implementasi cost-aware resource allocation",
                    ],
                    "estimated_effort": "4 weeks",
                },
                {
                    "phase": 4,
                    "title": "Privacy & Security",
                    "tasks": [
                        "Integrasi differential privacy layer",
                        "Implementasi anomaly detection untuk fraud",
                        "Security audit dan penetration testing",
                    ],
                    "estimated_effort": "3 weeks",
                },
                {
                    "phase": 5,
                    "title": "Testing & Launch",
                    "tasks": [
                        "A/B testing framework integration",
                        "Performance benchmarking dan optimization",
                        "Gradual rollout: 10% → 50% → 100% traffic",
                    ],
                    "estimated_effort": "3 weeks",
                },
            ],
            "potential_risks": [
                {
                    "risk": "Data pengguna tidak mencukupi untuk training GNN",
                    "mitigation": "Gunakan transfer learning dari pretrained GNN + data augmentation",
                    "severity": "high",
                },
                {
                    "risk": "Biaya infrastruktur membengkak",
                    "mitigation": "Implementasi auto-scaling dan cost-aware routing sejak awal",
                    "severity": "medium",
                },
                {
                    "risk": "Privasi pengguna terlanggar",
                    "mitigation": "Differential privacy di setiap layer data, audit berkala",
                    "severity": "high",
                },
                {
                    "risk": "Cold-start untuk game baru",
                    "mitigation": "Content-based feature extraction dari metadata game + active learning",
                    "severity": "medium",
                },
            ],
            "confidence": judgment.get("confidence", 0.85),
            "alternative_solutions": [
                {
                    "title": candidates_map.get(alt_id, {}).get("title", "Alternative"),
                    "reason_not_selected": (
                        "Meskipun memiliki kelebihan di aspek tertentu, "
                        "solusi ini tidak memberikan keseimbangan optimal "
                        "antara akurasi, biaya, dan skalabilitas"
                    ),
                }
                for alt_id in judgment.get("alternative_solutions_considered", [])
            ],
            "deliberation_metadata": {
                "total_agents_involved": len(agents_involved),
                "total_ideas_generated": total_ideas,
                "total_iterations": iteration_count,
                "duration_ms": 45000,
                "session_id": session_id,
            },
        }

    await _take_stage_snapshot(state, "final_output")

    return {
        "final_output": final_output,
        "current_stage": "completed",
        "status": "completed",
        "events": [_make_event("completed", {"output_summary": final_output.get("executive_summary", "")})],
    }
