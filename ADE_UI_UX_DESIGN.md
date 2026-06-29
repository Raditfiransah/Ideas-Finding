# AI Deliberation Engine (ADE) — UI/UX Design Document

> **Status:** Draft v1  
> **Tujuan:** Panduan UI/UX untuk AI coding agent  
> **Fokus:** Bukan implementasi kode, melainkan user experience, layout, interaksi, dan visual behavior

---

## Daftar Isi

1. [Filosofi UX](#1-filosofi-ux)
2. [Konsep UI — ADE Studio](#2-konsep-ui--ade-studio)
3. [Layout Master](#3-layout-master)
4. [Mode 1: Executive Mode](#4-mode-1-executive-mode)
5. [Mode 2: Deliberation Studio](#5-mode-2-deliberation-studio)
6. [Flow Input — Setelah User Prompt](#6-flow-input--setelah-user-prompt)
7. [Workspace Utama](#7-workspace-utama)
8. [Stage Visualization](#8-stage-visualization)
9. [Idea Card & Detail](#9-idea-card--detail)
10. [Knowledge Pool — Kanvas Ide](#10-knowledge-pool--kanvas-ide)
11. [Clustering View](#11-clustering-view)
12. [Fusion View](#12-fusion-view)
13. [Discussion View](#13-discussion-view)
14. [Judge & Final Output](#14-judge--final-output)
15. [Confidence Timeline](#15-confidence-timeline)
16. [Graph View — Deliberation Graph](#16-graph-view--deliberation-graph)
17. [Agent Dashboard](#17-agent-dashboard)
18. [Right Sidebar — Session Info](#18-right-sidebar--session-info)
19. [History & Replay](#19-history--replay)
20. [Tree of Thought View](#20-tree-of-thought-view)
21. [Mindmap View](#21-mindmap-view)
22. [Workflow Animation](#22-workflow-animation)
23. [Komponen UI Lengkap](#23-komponen-ui-lengkap)
24. [Aturan Interaksi](#24-aturan-interaksi)
25. [Filosofi Visual](#25-filosofi-visual)
26. [Tech Stack Saran](#26-tech-stack-saran)

---

## 1. Filosofi UX

Jangan membuat pengguna merasa sedang **mengobrol dengan AI**.

Buat mereka merasa sedang **menghadiri rapat dewan pakar**, di mana mereka bisa mengamati seluruh proses, ikut memahami alasan di balik keputusan, dan menelusuri bagaimana sebuah solusi akhirnya dipilih.

### Prinsip UX

| Prinsip | Deskripsi |
|---|---|
| **Observable** | User harus bisa melihat setiap tahap proses secara real-time |
| **Explainable** | Setiap keputusan bisa ditelusuri balik ke ide dan bukti asalnya |
| **Non-linear** | User bisa eksplorasi, tidak terpaku pada satu alur linear |
| **Spatial** | Ide punya "ruang" — bisa dilihat, dipindah, dikelompokkan |
| **Temporal** | User bisa melihat bagaimana keyakinan (confidence) berubah seiring waktu |
| **Multi-level** | Dari ringkasan eksekutif sampai detail reasoning, semuanya tersedia |

### Yang Tidak Boleh

```
❌ Chat bubble seperti WhatsApp/Telegram
❌ Satu kolom respons linear
❌ Menyembunyikan proses thinking
❌ Hanya menampilkan jawaban akhir
❌ User tidak bisa interaksi dengan proses
```

---

## 2. Konsep UI — ADE Studio

Nama: **AI Deliberation Studio** atau **ADE Studio**

### Metafora Visual

ADE Studio adalah gabungan dari tiga ruang:

```
┌─────────────────────────────────────┐
│                                     │
│    🎛️  Control Room                 │
│    Memantau seluruh proses           │
│    Status agent, pipeline, logging   │
│                                     │
├─────────────────────────────────────┤
│                                     │
│    🪑  Meeting Room                  │
│    Diskusi para agent                │
│    Argumen, counter-argumen, voting  │
│                                     │
├─────────────────────────────────────┤
│                                     │
│    🔬  Research Lab                  │
│    Ide, evidence, clustering, fusion │
│    Analisis mendalam, perbandingan   │
│                                     │
└─────────────────────────────────────┘
```

### Tagline UX

> _"Watch AI think. Explore the reasoning. Understand the decision."_

---

## 3. Layout Master

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Logo          ADE Studio    [Current Project]        Settings    Profile 🔔  │
│ ─── Top Navigation Bar ──────────────────────────────────────────────────── │
├──────────────┬───────────────────────────────────────────────┬────────────────┤
│              │                                               │                │
│  Left        │           Main Workspace                     │  Right        │
│  Sidebar     │                                               │  Sidebar      │
│              │                                               │                │
│  📁 Projects │    ┌───────────────────────────────────┐      │  ⚙️ Session   │
│  📜 History  │    │                                   │      │  Status       │
│  📋 Templates│    │     Workspace Canvas / View       │      │              │
│  🤖 Agents   │    │                                   │      │  🟢 Running   │
│  ⚙️ Settings  │    │     (berubah sesuai stage)       │      │  9 Agents     │
│              │    │                                   │      │  34 Ideas     │
│              │    │                                   │      │  7 Clusters   │
│              │    └───────────────────────────────────┘      │  3 Fusion     │
│              │                                               │  1 Judge      │
│              │                                               │              │
│              │    ┌───────────────────────────────────┐      │  ⏱ 2m 13s    │
│              │    │                                   │      │              │
│              │    │     Detail Panel / Reasoning      │      │  🧠 Memory   │
│              │    │                                   │      │  Usage       │
│              │    └───────────────────────────────────┘      │              │
│              │                                               │              │
├──────────────┴───────────────────────────────────────────────┴────────────────┤
│                                 Status Bar                                   │
│  Pipeline: Understanding → Planning → Ideas → Discussion → Fusion → Judge    │
│  [████████████████░░░░░░░░░░░░░░░░░░░░░░░]  62%                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Breakpoints & Responsivitas

| Breakpoint | Layout |
|---|---|
| ≥1440px | Full 3-column (Sidebar + Workspace + Right Panel) |
| 1024–1439px | 2-column (Workspace + collapsible panels) |
| 768–1023px | Single column with bottom sheet |
| <768px | Mobile — stacked, swipeable stages |

---

## 4. Mode 1: Executive Mode

### Target User

Kebanyakan user — yang cuma pengen jawaban cepat.

### Tampilan

Sederhana seperti ChatGPT, tapi dengan sentuhan ADE.

```
┌────────────────────────────────────────────┐
│  AI Deliberation Studio          ⚡  Mode  │
├────────────────────────────────────────────┤
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ Bagaimana membangun aplikasi       │    │
│  │ rekomendasi game?                  │    │
│  └────────────────────────────────────┘    │
│                                            │
│  ── Proses Deliberasi ─────────────────    │
│                                            │
│  ✅ Problem Understanding                  │
│  ✅ Task Decomposition                     │
│  🔄 Idea Generation (3/5 agents)          │
│  ⏳ Discussion                             │
│  ⏳ Fusion                                 │
│  ⏳ Judge                                  │
│                                            │
│  ──────────────────────────────────────    │
│                                            │
│  Ketika selesai:                           │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ 📋 Executive Summary               │    │
│  │                                    │    │
│  │ Hybrid Recommendation System       │    │
│  │ dengan Collaborative Filtering     │    │
│  │ + Content-Based + GNN Ensemble     │    │
│  │                                    │    │
│  │ Confidence: 94%                    │    │
│  │                                    │    │
│  │ [Lihat Proses Berpikir] 🔍         │    │
│  └────────────────────────────────────┘    │
│                                            │
└────────────────────────────────────────────┘
```

### Behavior

- Mode ini adalah **default** untuk pengguna baru.
- Progress pipeline ditampilkan sebagai checklist sederhana.
- Setelah selesai, tampilkan **Executive Summary** + tombol **"Lihat Proses Berpikir"**.
- Klik tombol tersebut → beralih ke **Mode 2: Deliberation Studio**.

---

## 5. Mode 2: Deliberation Studio

### Target User

Developer, peneliti, power user yang ingin melihat detail proses.

### Tampilan

Dashboard interaktif penuh.

```
┌───────────────────────────────────────────────────────────────────────────┐
│ Logo    ADE Studio    🔬 Deliberation Studio           Settings   Profile │
├────────────┬──────────────────────────────────────────┬───────────────────┤
│            │ Pipeline Timeline                        │  Agent Panel      │
│ Projects   │ ────────────────────────────────────     │  ───────────────  │
│ History    │ Understanding  ✅   Ideas  🔄   Fusion   │  Analyst     🟢  │
│ Templates  │ Planning  ✅   Cluster  🔄   Judge      │  Engineer    🟢  │
│ Agents     │ ────────────────────────────────────     │  Researcher  🔄  │
│ Settings   │                                          │  Critic      ⏳  │
│            │  Knowledge Canvas                        │  Security    ⏳  │
│            │  ┌────────────────────────────────┐      │  Economist   ✅  │
│            │  │ [Idea Cards] [Clusters]        │      │  Creative    ✅  │
│            │  │ [Fusion Graph]                 │      │  ─────────────  │
│            │  │                                │      │                  │
│            │  │                                │      │  Session Stats   │
│            │  └────────────────────────────────┘      │  9 Agents        │
│            │                                          │  34 Ideas        │
│            │  Detail Panel                            │  7 Clusters      │
│            │  ┌────────────────────────────────┐      │  3 Fusion        │
│            │  │ Hybrid Recommendation          │      │  ⏱ 2m 13s       │
│            │  │ Confidence: 94%                │      │                  │
│            │  │ Reasoning: ...                 │      │  🧠 Memory       │
│            │  │ Evidence: [3 refs]             │      │  Graph           │
│            │  │ Risks: [2 identified]          │      │                  │
│            │  └────────────────────────────────┘      │                  │
├────────────┴──────────────────────────────────────────┴───────────────────┤
│ Status Bar: Pipeline [████████████████░░░░░░░░░░░░] 62%   ⏱ 2m 13s       │
└───────────────────────────────────────────────────────────────────────────┘
```

### Fitur Mode 2

- **Real-time agent monitoring** — lihat status setiap agent.
- **Knowledge Canvas** — kanvas interaktif dengan idea cards.
- **Pipeline navigasi** — klik stage mana pun untuk melihat detail.
- **Multi-view** — switch antara Graph View, Mindmap, Tree of Thought.
- **Detail reasoning** — klik ide mana pun → lihat full reasoning.

---

## 6. Flow Input — Setelah User Prompt

Yang muncul **jangan langsung jawaban**.

### Stage 1: Understanding

```
┌────────────────────────────────────────────┐
│  🔍 Understanding Problem...               │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ Problem                            │    │
│  │ Bagaimana membangun aplikasi       │    │
│  │ rekomendasi game?                  │    │
│  │                                    │    │
│  │ Goal                               │    │
│  │ Sistem rekomendasi yang akurat,    │    │
│  │ scalable, dan personal.            │    │
│  │                                    │    │
│  │ Constraints                        │    │
│  │ Budget, timeline, data available   │    │
│  └────────────────────────────────────┘    │
│                                            │
│  ✅ Problem Understanding Complete         │
└────────────────────────────────────────────┘
```

### Stage 2: Agent Selection

```
┌────────────────────────────────────────────┐
│  🤖 Selecting Agents...                    │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │                                     │    │
│  │  Analyst        🟢 Selected         │    │
│  │  Engineer       🟢 Selected         │    │
│  │  Researcher     🟢 Selected         │    │
│  │  Critic         🟢 Selected         │    │
│  │  Security       🟢 Selected         │    │
│  │  Economist      🟢 Selected         │    │
│  │  Creative       🟢 Selected         │    │
│  │                                     │    │
│  │  [Configure Agents]                 │    │
│  └────────────────────────────────────┘    │
│                                            │
│  ✅ 7 Agents Selected                      │
└────────────────────────────────────────────┘
```

### Stage 3: Generating Ideas

```
┌────────────────────────────────────────────┐
│  💡 Generating Ideas...                    │
│                                            │
│  Analyst     ████████░░░░  5 ideas  🟢    │
│  Engineer    ██████░░░░░░  4 ideas  🟢    │
│  Researcher  ████████████  5 ideas  🔄    │
│  Critic      ██░░░░░░░░░░  2 ideas  ⏳    │
│  Security    ░░░░░░░░░░░░  waiting  ⏳    │
│  Economist   ██████████░░  4 ideas  🟢    │
│  Creative    ████████░░░░  5 ideas  🟢    │
│                                            │
│  Total: 30/35 ideas generated              │
└────────────────────────────────────────────┘
```

### Transition Effect

Antara setiap stage, gunakan **smooth morphing transition**:

```
Understanding ──➤ Selecting ──➤ Generating ──➤ ...
     │               │               │
     ▼               ▼               ▼
  Fade out        Slide in        Scale up
  + shrink        + expand        + glow
```

Bukan loading spinner biasa. Setiap transisi harus terasa **hidup**.

---

## 7. Workspace Utama

### Default View — Pipeline + Canvas

```
┌──────────────────────────────────────────────────────────────┐
│  Pipeline Navigator                                          │
│  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐│
│  │Under-│→│Plan- │→│Idea  │→│Cross │→│Fusion│→│Judge ││
│  │stand │  │ning  │  │Gen   │  │Review│  │      │  │      ││
│  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘│
│     ✅        ✅        🔄        ⏳        ⏳        ⏳    │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  Workspace Content (berubah sesuai stage yang dipilih)       │
│                                                              │
│  Misal: Idea Generation                                      │
│                                                              │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐       │
│  │ Analyst  │  │Engineer │  │Researcher│  │ Critic  │       │
│  │ 5 Ideas  │  │ 4 Ideas │  │ 5 Ideas  │  │ 2 Ideas │       │
│  │ 🟢 Done  │  │ 🟢 Done │  │ 🔄 Gen  │  │ ⏳ Wait │       │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘       │
│                                                              │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐                     │
│  │Security  │  │Economist│  │ Creative│                     │
│  │ ⏳ Wait  │  │ 🟢 Done │  │ 🟢 Done │                     │
│  └─────────┘  └─────────┘  └─────────┘                     │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### Behavior

- Setiap **stage** bisa diklik → workspace berubah sesuai stage.
- Pipeline navigator tetap terlihat di atas.
- Stage yang sudah selesai (✅) bisa dibuka kembali untuk review.
- Stage yang belum dimulai (⏳) menampilkan "Menunggu giliran..."
- Ada **animasi transisi** saat pindah stage.

---

## 8. Stage Visualization

Setiap stage punya tampilan yang berbeda.

### Problem Understanding

```
┌────────────────────────────────────────────┐
│  📋 Problem Understanding                  │
│                                            │
│  ┌────── Problem ──────────────────────┐   │
│  │ Bagaimana membangun aplikasi        │   │
│  │ rekomendasi game yang akurat?       │   │
│  └─────────────────────────────────────┘   │
│                                            │
│  Goal              Constraints             │
│  ┌────────────┐   ┌────────────────────┐   │
│  │ Akurat      │   │ Budget terbatas    │   │
│  │ Scalable    │   │ Data sedikit       │   │
│  │ Personal    │   │ Timeline 3 bulan   │   │
│  └────────────┘   └────────────────────┘   │
│                                            │
│  Unknowns              Success Criteria    │
│  ┌────────────┐   ┌────────────────────┐   │
│  │ User pref  │   │ Precision > 85%    │   │
│  │ Data fmt   │   │ Latency < 200ms    │   │
│  └────────────┘   └────────────────────┘   │
└────────────────────────────────────────────┘
```

### Task Decomposition

```
┌────────────────────────────────────────────┐
│  📦 Task Decomposition                     │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │                                    │    │
│  │  📊 Data        🔧 Algorithm       │    │
│  │  ┌────────┐    ┌────────────┐      │    │
│  │  │Collect │    │Collab      │      │    │
│  │  │Clean   │    │Content     │      │    │
│  │  │Feature │    │Hybrid      │      │    │
│  │  └────────┘    └────────────┘      │    │
│  │                                    │    │
│  │  ☁️ Deployment   🔒 Security       │    │
│  │  ┌────────┐    ┌────────────┐      │    │
│  │  │Docker  │    │Auth        │      │    │
│  │  │K8s     │    │Encryption  │      │    │
│  │  │CI/CD   │    │GDPR        │      │    │
│  │  └────────┘    └────────────┘      │    │
│  │                                    │    │
│  │  💰 Cost         📊 Evaluation     │    │
│  │  ┌────────┐    ┌────────────┐      │    │
│  │  │Compute │    │A/B Test    │      │    │
│  │  │Storage │    │Metrics     │      │    │
│  │  │API     │    │Monitoring  │      │    │
│  │  └────────┘    └────────────┘      │    │
│  │                                    │    │
│  └────────────────────────────────────┘    │
└────────────────────────────────────────────┘
```

### Idea Generation (per Agent)

```
┌────────────────────────────────────────────┐
│  💡 Analyst — 5 Ideas Generated            │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ Idea 1: Collaborative Filtering    │    │
│  │ Confidence: 91%                    │    │
│  │ Summary: Rekomendasi berdasarkan   │    │
│  │ user-item interaction matrix       │    │
│  │ [Lihat Detail →]                   │    │
│  └────────────────────────────────────┘    │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ Idea 2: Hybrid Recommendation      │    │
│  │ Confidence: 94%                    │    │
│  │ Summary: Gabungan collaborative +  │    │
│  │ content-based + demographic        │    │
│  │ [Lihat Detail →]                   │    │
│  └────────────────────────────────────┘    │
│                                            │
│  ┌────────────────────────────────────┐    │
│  │ Idea 3: Graph Neural Network       │    │
│  │ Confidence: 74%                    │    │
│  │ Summary: Gunakan GNN untuk         │    │
│  │ memodelkan relasi user-game        │    │
│  │ [Lihat Detail →]                   │    │
│  └────────────────────────────────────┘    │
└────────────────────────────────────────────┘
```

---

## 9. Idea Card & Detail

### Idea Card (Default)

```
┌────────────────────────────────┐
│ 💡 Hybrid Recommendation       │
│                                │
│ Analyst · #2                   │
│                                │
│ ┌──────────────────────────┐   │
│ │ ████████████████░░░ 94%  │   │
│ └──────────────────────────┘   │
│                                │
│ Gabungan collaborative +       │
│ content-based + demographic    │
│                                │
│ 🟢 Adv: 4  🔴 Risk: 2         │
│ 📚 Evid: 3  💰 Cost: Medium   │
└────────────────────────────────┘
```

### Idea Detail (Expanded)

```
┌──────────────────────────────────────────────────────────────┐
│  💡 Hybrid Recommendation                    [Close] [Share] │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  Agent: Analyst         Confidence: 94%                      │
│  Category: Algorithm    Created: 2m ago                      │
│                                                              │
│  ── Summary ───────────────────────────────────────────────  │
│  Menggabungkan collaborative filtering, content-based,       │
│  dan demographic filtering untuk menghasilkan rekomendasi    │
│  yang akurat meskipun dalam kondisi cold-start.              │
│                                                              │
│  ── Reasoning ────────────────────────────────────────────── │
│  Collaborative filtering bekerja baik ketika ada banyak      │
│  interaksi user-item. Namun saat cold-start, content-based   │
│  bisa menjadi fallback. Demographic menambahkan personalisasi│
│  berdasarkan kelompok usia, genre favorit, dll.              │
│                                                              │
│  ── Advantages ───────────────────────────────────────────── │
│  ✅ Akurasi tinggi (94% confidence)                          │
│  ✅ Mengatasi cold-start problem                             │
│  ✅ Personalisasi lebih baik                                 │
│  ✅ Scalable dengan distributed computing                    │
│                                                              │
│  ── Disadvantages ────────────────────────────────────────── │
│  ❌ Kompleksitas implementasi lebih tinggi                   │
│  ❌ Memerlukan lebih banyak resource komputasi               │
│  ❌ Maintenance overhead untuk 3 model                       │
│                                                              │
│  ── Risks ────────────────────────────────────────────────── │
│  ⚠️ Data imbalance bisa menurunkan kualitas                  │
│  ⚠️ Latency bisa meningkat jika tidak dioptimasi            │
│                                                              │
│  ── Assumptions ──────────────────────────────────────────── │
│  📌 Data user-game tersedia minimal 1000 interaksi           │
│  📌 Game memiliki metadata yang cukup (genre, platform, dll) │
│                                                              │
│  ── Evidence ─────────────────────────────────────────────── │
│  📚 Koren, Y. (2022) — Hybrid recommender systems survey    │
│  📚 Burke, R. (2020) — Hybrid web recommender systems       │
│  📚 Experimental results: 94% precision on MovieLens dataset │
│                                                              │
│  ── Required Resources ──────────────────────────────────── │
│  💻 2x GPU (16GB VRAM) untuk training                        │
│  💻 Vector database (Pinecone/Weaviate)                      │
│  💻 Redis untuk caching                                     │
│                                                              │
│  ── Metadata ─────────────────────────────────────────────── │
│  ID: analyst_002                                            │
│  Generated: 2m 13s ago                                      │
│  Iteration: 1                                                │
│  Status: Active                                              │
└──────────────────────────────────────────────────────────────┘
```

### Interaksi Idea Card

| Aksi | Hasil |
|---|---|
| **Click** | Buka detail panel di bawah/samping |
| **Double-click** | Buka modal penuh |
| **Drag** | Pindah ke cluster atau fusion area |
| **Hover** | Tooltip ringkasan |
| **Right-click** | Menu: Share, Compare, Flag, Add Note |
| **Select + Ctrl** | Multi-select untuk fusion |

---

## 10. Knowledge Pool — Kanvas Ide

Ini adalah fitur **killer visual**.

Semua ide dari seluruh agent ditampilkan sebagai **card** di kanvas interaktif.

```
┌──────────────────────────────────────────────────────────────────┐
│  🧠 Knowledge Pool          [Filter ▼] [Sort ▼] [Search...]     │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Hybrid   │  │Collab    │  │Deep      │  │Content   │       │
│  │ 94%      │  │ 91%      │  │Learning  │  │Based     │       │
│  │ Engineer │  │Researcher│  │ 76%      │  │ 88%      │       │
│  │          │  │          │  │ Analyst  │  │ Engineer │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │OAuth     │  │JWT       │  │RBAC      │  │Biometric │       │
│  │ 85%      │  │ 79%      │  │ 82%      │  │ 67%      │       │
│  │Security  │  │Security  │  │Security  │  │Security  │       │
│  │          │  │          │  │          │  │          │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │Docker    │  │Kubernetes│  │Serverless│  │Edge      │       │
│  │ 90%      │  │ 87%      │  │ 78%      │  │ 65%      │       │
│  │Engineer  │  │DevOps    │  │Economist │  │Creative  │       │
│  │          │  │          │  │          │  │          │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
│                                                                  │
│  [Drag to cluster]  [Select for fusion]  [Compare selected]    │
└──────────────────────────────────────────────────────────────────┘
```

### Fitur Kanvas

| Fitur | Deskripsi |
|---|---|
| **Drag & Drop** | Pindah card bebas di kanvas |
| **Filter** | Berdasarkan agent, confidence, kategori, risiko |
| **Sort** | By confidence, date, agent, category |
| **Search** | Full-text search ide |
| **Zoom** | Zoom in/out kanvas |
| **Select** | Multi-select untuk fusion atau perbandingan |
| **Auto-layout** | Atur ulang posisi card otomatis |
| **Snapshot** | Simpan keadaan kanvas saat ini |

---

## 11. Clustering View

Setelah clustering, card berubah secara visual.

### Sebelum Clustering

```
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
│ Hybrid   │  │Collab    │  │Content   │  │Docker    │
│ 94%      │  │ 91%      │  │ 88%      │  │ 90%      │
│ Engineer │  │Researcher│  │ Engineer │  │ Engineer │
└──────────┘  └──────────┘  └──────────┘  └──────────┘
```

### Sesudah Clustering

```
┌─── Cluster: Recommendation ─────────────────────────────────┐
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ Hybrid   │  │Collab    │  │Content   │                   │
│  │ 94%      │  │ 91%      │  │ 88%      │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
│  [Fuse Selected]                                             │
└──────────────────────────────────────────────────────────────┘

┌─── Cluster: Security ───────────────────────────────────────┐
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ OAuth    │  │ JWT      │  │ RBAC     │                   │
│  │ 85%      │  │ 79%      │  │ 82%      │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
└──────────────────────────────────────────────────────────────┘

┌─── Cluster: Deployment ─────────────────────────────────────┐
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ Docker   │  │Kubernetes│  │Serverless│                   │
│  │ 90%      │  │ 87%      │  │ 78%      │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
└──────────────────────────────────────────────────────────────┘
```

### Visual Cluster

```
┌──────────────────────────────────────────────────┐
│  🗂️ Recommendation  (8 ideas)    [Fuse All] [+] │
│                                                  │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐           │
│  │Hybrid│ │Collab│ │Content│ │   GNN│           │
│  │ 94%  │ │ 91%  │ │ 88%  │ │ 76%  │           │
│  └──────┘ └──────┘ └──────┘ └──────┘           │
│                                                  │
│  ┌──────┐ ┌──────┐                               │
│  │Demo- │ │Matrix│                               │
│  │graph │ │ 72%  │                               │
│  │ 81%  │ │      │                               │
│  └──────┘ └──────┘                               │
└──────────────────────────────────────────────────┘
  ┌─── Security ───┐  ┌─── Deployment ───┐
  │ 4 ideas         │  │ 3 ideas          │
  │ [Expand]        │  │ [Expand]         │
  └─────────────────┘  └──────────────────┘
```

### Interaksi Cluster

| Aksi | Hasil |
|---|---|
| **Click cluster header** | Expand/collapse cluster |
| **Click "Fuse Selected"** | Buka fusion wizard dengan ide dari cluster |
| **Drag cluster** | Pindah posisi cluster di kanvas |
| **Hover cluster** | Lihat statistik cluster (avg confidence, count) |
| **Right-click cluster** | Rename, color, lock, export |

---

## 12. Fusion View

Visualisasi bagaimana ide-ide digabung menjadi solusi baru.

### Fusion Interface

```
┌──────────────────────────────────────────────────────────────┐
│  🔗 Idea Fusion                                              │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Pilih ide yang akan difusion:                       │    │
│  │                                                      │    │
│  │  ☑ Hybrid Recommendation        (Analyst · 94%)     │    │
│  │  ☑ Content-Based Filtering      (Engineer · 88%)    │    │
│  │  ☐ Collaborative Filtering      (Researcher · 91%)   │    │
│  │  ☑ OAuth + JWT Security         (Security · 85%)    │    │
│  │  ☐ Docker + Kubernetes          (DevOps · 90%)      │    │
│  │                                                      │    │
│  │  [Preview Fusion]    [Reset]    [Submit Fusion]     │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ── Fusion Preview ────────────────────────────────────────  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │                                                    │    │
│  │   Hybrid                  Content                  │    │
│  │   Recommendation  ────── Based                     │    │
│  │        │                      │                    │    │
│  │        └──────────┬───────────┘                    │    │
│  │                   │                                │    │
│  │              ┌────▼────┐                          │    │
│  │              │         │                          │    │
│  │              │ SECURE  │◄──── OAuth + JWT         │    │
│  │              │ HYBRID  │                          │    │
│  │              │ REC.    │                          │    │
│  │              │ SYSTEM  │                          │    │
│  │              │         │                          │    │
│  │              └─────────┘                          │    │
│  │                                                    │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ── Resulting Solution ────────────────────────────────────  │
│                                                              │
│  Title: Secure Hybrid Recommendation System                  │
│  Confidence: 92%                                             │
│  Source Ideas: 3 (Hybrid + Content + OAuth/JWT)              │
│  [Accept] [Modify] [Save as Template]                       │
└──────────────────────────────────────────────────────────────┘
```

### Fusion Animation

Saat fusion terjadi, tampilkan animasi:

```
    ┌──────────┐      ┌──────────┐
    │  Hybrid   │      │  Content  │
    │  94%      │      │  88%      │
    └─────┬─────┘      └─────┬─────┘
          │                  │
          └────────┬─────────┘
                   │
            ┌──────▼──────┐
            │   MERGING   │ ← animasi particle / glow
            │   ██████    │
            └──────┬──────┘
                   │
            ┌──────▼──────┐
            │   SECURE    │
            │   HYBRID    │
            │   92%       │ ← muncul dengan efek scale + glow
            └─────────────┘
```

---

## 13. Discussion View

Ini **bukan chat bubble**. Ini adalah **forum/thread**.

```
┌──────────────────────────────────────────────────────────────┐
│  💬 Discussion — Round 1                                     │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ 🧑‍🔬 Researcher                             2m ago    │  │
│  │                                                        │  │
│  │ Saya mendukung Hybrid Recommendation. Kombinasi        │  │
│  │ collaborative + content-based memberikan coverage      │  │
│  │ yang lebih luas, terutama di cold-start scenario.      │  │
│  │                                                        │  │
│  │ Evidence: Koren (2022) menunjukkan hybrid system       │  │
│  │ meningkatkan precision 15% dibanding single approach.  │  │
│  │                                                        │  │
│  │ [+1] [Reply] [Reference]                               │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ 👷 Engineer                                 1m ago    │  │
│  │                                                        │  │
│  │ Saya setuju dengan Hybrid. Namun Collaborative         │  │
│  │ Filtering punya kelemahan di scalability. Kita perlu   │  │
│  │ distributed computing untuk handle >1M users.          │  │
│  │                                                        │  │
│  │ Risk: Latency bisa meningkat 3x tanpa optimasi.        │  │
│  │ Mitigation: Gunakan approximate nearest neighbor.      │  │
│  │                                                        │  │
│  │ [+3] [Reply] [Reference]                               │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ 🛡️ Security                                30s ago    │  │
│  │                                                        │  │
│  │ ⚠️ Belum mempertimbangkan attack vector.               │  │
│  │                                                        │  │
│  │ Rekomendasi: tambahkan rate limiting, input             │  │
│  │ validation, dan encrypted user data.                   │  │
│  │                                                        │  │
│  │ [-2] [Reply] [Reference]                               │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ 💰 Economist                                just now   │  │
│  │                                                        │  │
│  │ Cost terlalu tinggi untuk 3 model berjalan parallel.   │  │
│  │ Estimasi: $12k/bulan untuk inference + training.       │  │
│  │                                                        │  │
│  │ Saran: Gunakan model cascade — panggil model berat     │  │
│  │ hanya jika model ringan tidak cukup confident.         │  │
│  │                                                        │  │
│  │ [+5] [Reply] [Reference]                               │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ── End of Round 1 ────────────────────────────────────────  │
│  [Start Round 2]  [Summarize]  [Export Discussion]          │
└──────────────────────────────────────────────────────────────┘
```

### Perbedaan dengan Chat

| Chat (❌) | Forum/Thread (✅) |
|---|---|
| Bubble chat ke atas | Post terstruktur ke bawah |
| Tidak ada label agent | Header agent jelas |
| Tidak ada metadata | Timestamp, vote, evidence |
| Tidak bisa reply spesifik | Bisa reply ke post tertentu |
| Tidak ada voting | +1 / -1 voting |
| Tidak ada references | Reference section explicit |

---

## 14. Judge & Final Output

### Judge View

```
┌──────────────────────────────────────────────────────────────┐
│  ⚖️ Judge — Final Evaluation                                │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Kandidat Solusi:                                    │    │
│  │                                                      │    │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐     │    │
│  │  │ Secure     │  │ Lightweight │  │ Edge-First │     │    │
│  │  │ Hybrid     │  │ Rec.       │  │ Rec.       │     │    │
│  │  │ 92% conf   │  │ 85% conf   │  │ 78% conf   │     │    │
│  │  │ ✅ Best    │  │            │  │            │     │    │
│  │  └────────────┘  └────────────┘  └────────────┘     │    │
│  │                                                      │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ── Judge Reasoning ───────────────────────────────────────  │
│                                                              │
│  Memilih Secure Hybrid Recommendation karena:                │
│  1. Confidence tertinggi (92%)                              │
│  2. Mengatasi cold-start (content-based fallback)           │
│  3. Security built-in (OAuth + JWT)                         │
│  4. Trade-off cost bisa dimitigasi dengan model cascade     │
│                                                              │
│  ── Trade-offs ────────────────────────────────────────────  │
│  • Performa vs Keamanan: tambahan 50ms latency               │
│  • Biaya vs Akurasi: $12k/bulan untuk 94% precision         │
│  • Kompleksitas vs Maintainability: 3 model parallel        │
│                                                              │
│  ── Alternative Considered ────────────────────────────────  │
│  • Lightweight Rec. (85%) — Tidak dipilih karena akurasi    │
│    tidak memenuhi success criteria (>85% precision)         │
│  • Edge-First Rec. (78%) — Tidak dipilih karena latency     │
│    requirement tidak sesuai untuk real-time                 │
│                                                              │
│  [Publish Final Output]  [Request Revision]  [Export]       │
└──────────────────────────────────────────────────────────────┘
```

### Final Output

```
┌──────────────────────────────────────────────────────────────┐
│  📋 Final Output — AI Deliberation Complete                  │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  ┌─ Executive Summary ──────────────────────────────────┐    │
│  │                                                      │    │
│  │  Solusi terpilih: Secure Hybrid Recommendation       │    │
│  │  System dengan Collaborative Filtering + Content-    │    │
│  │  Based + OAuth/JWT Security. Confidence 92%.         │    │
│  │                                                      │    │
│  │  Sistem ini memberikan akurasi tinggi (94%           │    │
│  │  precision), mengatasi cold-start, dan aman dari     │    │
│  │  basic attack vectors.                               │    │
│  │                                                      │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─ Implementation Plan ────────────────────────────────┐    │
│  │  Phase 1 (Week 1-2): Data pipeline + Basic model     │    │
│  │  Phase 2 (Week 3-4): Hybrid recommendation engine    │    │
│  │  Phase 3 (Week 5-6): Security + Auth integration     │    │
│  │  Phase 4 (Week 7-8): Testing + Deployment            │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─ Risks & Mitigations ───────────────────────────────┐    │
│  │  ⚠️ Data scarcity → Transfer learning + synthetic   │    │
│  │  ⚠️ High latency → Approximate nearest neighbor     │    │
│  │  ⚠️ Cost overrun → Model cascade + spot instances   │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─ Deliberation Stats ────────────────────────────────┐    │
│  │  9 Agents · 34 Ideas · 7 Clusters · 3 Fusion        │    │
│  │  2 Iterations · 4m 23s · Confidence: 67% → 92%      │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                              │
│  [Download Report]  [Share]  [Re-run]  [Open in Studio]     │
└──────────────────────────────────────────────────────────────┘
```

---

## 15. Confidence Timeline

Visualisasi bagaimana confidence berubah sepanjang proses deliberasi.

### Line Chart

```
Confidence
  100│
     │
   90│                      ────●────
     │                ────●──┘
   80│          ────●──┘
     │    ────●──┘
   70│ ●──┘
     │
   60│
     │
   ──┴─────────────────────────────────────────
      Idea    Cluster  Cross    Fusion   Judge
      Gen              Review
```

### Animasi Real-time

Selama deliberasi berjalan, timeline bergerak:

```
  80% ──➤ 82% ──➤ 85% ──➤ 91% ──➤ 92%
  Idea    Norm    Cluster  Fusion   Judge
```

Setiap kenaikan confidence disertai **tooltip** yang menjelaskan penyebabnya:

```
📈 Confidence naik 85% → 91%
Penyebab: Fusion menggabungkan 3 ide kuat
(Hybrid 94% + Content 88% + Security 85%)
```

---

## 16. Graph View — Deliberation Graph

### Tampilan Graph

```
              ┌──────────┐
              │ Problem  │
              └────┬─────┘
                   │
         ┌─────────┼─────────┐
         │         │         │
    ┌────▼───┐ ┌──▼───┐ ┌───▼────┐
    │Analyst │ │Engine│ │Researc │
    │5 ideas │ │4 ide │ │5 ideas │
    └────┬───┘ └──┬───┘ └───┬────┘
         │        │         │
         └───┬────┼────┬────┘
             │    │    │
        ┌────▼────▼────▼────┐
        │  Knowledge Pool   │
        │   14 ideas        │
        └────────┬──────────┘
                 │
          ┌──────▼──────┐
          │   Cluster   │
          │  3 Groups   │
          └──────┬──────┘
                 │
          ┌──────▼──────┐
          │    Fusion   │
          │  2 Solution │
          └──────┬──────┘
                 │
            ┌────▼────┐
            │  Judge  │
            │  Final  │
            └─────────┘
```

### Interaksi Graph Node

| Aksi | Hasil |
|---|---|
| **Click node** | Lihat detail entitas (agent, ide, cluster) |
| **Click edge** | Lihat hubungan (apa yang mengalir dari A ke B) |
| **Hover node** | Tooltip: nama + statistik singkat |
| **Drag node** | Atur posisi manual |
| **Zoom** | Zoom in/out graph |
| **Auto-layout** | Force-directed / hierarchical / radial |
| **Filter** | Tampilkan/sembunyikan node berdasarkan tipe |

### Edge Label

Setiap edge (garis) menampilkan **apa yang dikirim**:

```
Analyst ──── 5 ideas ────➤ Knowledge Pool
                            │
Knowledge Pool ── 14 ideas ──➤ Cluster
                            │
Cluster ── Top 2 groups ──➤ Fusion
                            │
Fusion ── 2 candidates ──➤ Judge
```

---

## 17. Agent Dashboard

### Tampilan

```
┌──────────────────────────────────────────────────────────────┐
│  🤖 Agent Dashboard                                         │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 🧑‍🔬     │  │ 👷      │  │ 🔬      │  │ 🧐      │   │
│  │ Analyst  │  │ Engineer │  │Researcher│  │ Critic   │   │
│  │ 🟢 Done  │  │ 🟢 Done  │  │ 🔄 Gen   │  │ ⏳ Wait  │   │
│  │ 5 ideas  │  │ 4 ideas  │  │ 3/5 ide  │  │          │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 🛡️      │  │ 💰      │  │ 🎨      │  │ ⚖️      │   │
│  │ Security │  │Economist │  │ Creative │  │  Judge   │   │
│  │ ⏳ Wait  │  │ 🟢 Done  │  │ 🟢 Done  │  │ ⏳ Wait  │   │
│  │          │  │ 4 ideas  │  │ 5 ideas  │  │          │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                              │
│  ── Session Summary ──────────────────────────────────────── │
│  7/7 agents active · 27/35 ideas generated                  │
│  ETA: 45s remaining                                         │
└──────────────────────────────────────────────────────────────┘
```

### Agent Status Indicator

| Status | Warna | Ikon |
|---|---|---|
| **Thinking** | 🟡 Yellow | 💭 |
| **Done** | 🟢 Green | ✅ |
| **Waiting** | ⏳ Gray | ⏳ |
| **Reviewing** | 🔵 Blue | 📖 |
| **Error** | 🔴 Red | ❌ |

### Agent Detail (Click)

```
┌──────────────────────────────────────────────┐
│  🧑‍🔬 Analyst                                │
│  ─────────────────────────────────────────── │
│  Status: ✅ Done (5 ideas generated)         │
│  Thinking time: 23s                          │
│  Model: GPT-4o                               │
│  Temperature: 0.7                            │
│                                              │
│  Ideas:                                      │
│  ┌────────────────────────────────────┐     │
│  │ 1. Collaborative Filtering (91%)  │     │
│  │ 2. Hybrid Recommendation (94%)    │     │
│  │ 3. GNN (74%)                      │     │
│  │ 4. Matrix Factorization (82%)    │     │
│  │ 5. Demographic Filtering (78%)   │     │
│  └────────────────────────────────────┘     │
│                                              │
│  [View Full Reasoning]  [Disable Agent]     │
└──────────────────────────────────────────────┘
```

---

## 18. Right Sidebar — Session Info

```
┌────────────────────────────┐
│  ⚙️ Session               │
│  ───────────────────────── │
│  🟢 Running                │
│  Session ID: #ade-20260629│
│                            │
│  ── Stats ─────────────── │
│  9 Agents Active           │
│  34 Ideas Generated        │
│  7 Clusters Formed         │
│  3 Fusion Candidates       │
│  1 Judge Ready             │
│                            │
│  ⏱ Elapsed: 2m 13s        │
│  ⏳ ETA: 45s               │
│                            │
│  ── Memory ────────────── │
│  🧠 Session: 234KB        │
│  📚 Knowledge Pool: 892KB │
│  🔗 Vector Index: 1.2MB   │
│                            │
│  ── Pipeline ──────────── │
│  ✅ Understanding         │
│  ✅ Planning              │
│  🔄 Idea Generation       │
│  ⏳ Cross Review          │
│  ⏳ Fusion                │
│  ⏳ Judge                 │
│                            │
│  ── Quick Actions ─────── │
│  [⏸ Pause] [🔄 Restart]  │
│  [📥 Export] [🔍 Search] │
└────────────────────────────┘
```

### Collapsible

Sidebar bisa di-collapse menjadi ikon saja:

```
[⚙️]  [9]  [34]  [2m]
```

---

## 19. History & Replay

### History List

```
┌──────────────────────────────────────────────┐
│  📜 History                                  │
│  ─────────────────────────────────────────── │
│                                              │
│  Today                                       │
│  ┌────────────────────────────────────────┐  │
│  │ 🔵 Build AI Recommendation System     │  │
│  │    9 agents · 34 ideas · 4m 23s      │  │
│  │    Confidence: 92%                    │  │
│  │    [Open] [Replay] [Compare]          │  │
│  └────────────────────────────────────────┘  │
│                                              │
│  Yesterday                                   │
│  ┌────────────────────────────────────────┐  │
│  │ 🟢 Cybersecurity Audit                │  │
│  │    7 agents · 22 ideas · 3m 10s      │  │
│  │    Confidence: 88%                    │  │
│  │    [Open] [Replay] [Compare]          │  │
│  └────────────────────────────────────────┘  │
│                                              │
│  ┌────────────────────────────────────────┐  │
│  │ 🟡 Microservices Migration            │  │
│  │    6 agents · 18 ideas · 2m 45s      │  │
│  │    Confidence: 85%                    │  │
│  │    [Open] [Replay] [Compare]          │  │
│  └────────────────────────────────────────┘  │
└──────────────────────────────────────────────┘
```

### Replay Mode

User bisa **memutar ulang** seluruh sesi deliberasi seperti video.

```
┌──────────────────────────────────────────────┐
│  ▶️ Replay: AI Recommendation System         │
│  ─────────────────────────────────────────── │
│                                              │
│  ⏪ ⏸ ⏩ [████████░░░░░░░░░░] 00:45 / 04:23 │
│                                              │
│  Kecepatan: [1x ▼]                          │
│                                              │
│  Timeline:                                   │
│  ┌────┬────┬────┬────┬────┬────┬────┬────┐  │
│  │Und │Plan│Ide │Norm│Clus│Rev │Fus │Judge│  │
│  │    │    │ 🔥 │    │    │    │    │    │  │
│  └────┴────┴────┴────┴────┴────┴────┴────┘  │
│                                              │
│  Live Log:                                   │
│  [00:23] Analyst generated 5 ideas          │
│  [00:31] Researcher generated 5 ideas       │
│  [00:45] 🔥 Engineer generating...          │
│                                              │
│  [Exit Replay]                               │
└──────────────────────────────────────────────┘
```

---

## 20. Tree of Thought View

Visualisasi pohon reasoning yang bisa di-explore.

```
┌──────────────────────────────────────────────────────────────┐
│  🌳 Tree of Thought                                          │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│  ❓ Problem: Build Recommendation System                     │
│  │                                                           │
│  ├── 💡 Hybrid Recommendation (94%)                          │
│  │   ├── ✅ Advantage: Akurasi tinggi                        │
│  │   ├── ✅ Advantage: Cold-start solution                   │
│  │   ├── ❌ Disadvantage: Kompleksitas tinggi                │
│  │   ├── ⚠️ Risk: Latency                                   │
│  │   └── 📚 Evidence: Koren (2022)                          │
│  │                                                           │
│  ├── 💡 Collaborative Filtering (91%)                        │
│  │   ├── ✅ Advantage: Sederhana                             │
│  │   ├── ❌ Disadvantage: Cold-start problem                 │
│  │   ├── ⚠️ Risk: Scalability                               │
│  │   └── 📚 Evidence: MovieLens benchmark                   │
│  │                                                           │
│  ├── 💡 GNN (74%)                                            │
│  │   ├── ✅ Advantage: Relasi kompleks                      │
│  │   ├── ❌ Disadvantage: Resource berat                     │
│  │   └── ⚠️ Risk: Overfitting                               │
│  │                                                           │
│  └── 🔗 Fusion: Secure Hybrid                               │
│      ├── 🟢 Strength: Balanced                               │
│      ├── 🔴 Weakness: Biaya                                  │
│      └── ⚖️ Trade-off: Performance vs Security              │
│                                                              │
│  [Collapse All] [Expand All] [Export as Mindmap]            │
└──────────────────────────────────────────────────────────────┘
```

### Interaksi

| Aksi | Hasil |
|---|---|
| **Click ▶** | Expand/collapse cabang |
| **Click node** | Lihat detail lengkap |
| **Drag node** | Rearrange tree |
| **Search** | Cari node tertentu |
| **Highlight path** | Sorot jalur dari akar ke node |

---

## 21. Mindmap View

```
┌──────────────────────────────────────────────────────────────┐
│  🧠 Mindmap View                                            │
│  ─────────────────────────────────────────────────────────── │
│                                                              │
│                    ┌─────────────┐                           │
│                    │   PROBLEM   │                           │
│                    │   Rec. Sys  │                           │
│                    └──────┬──────┘                           │
│                           │                                  │
│          ┌────────────────┼────────────────┐                │
│          │                │                │                │
│    ┌─────▼─────┐   ┌─────▼─────┐   ┌─────▼─────┐          │
│    │ ALGORITHM │   │  SECURITY  │   │DEPLOYMENT │          │
│    └─────┬─────┘   └─────┬─────┘   └─────┬─────┘          │
│          │                │                │                │
│    ┌─────┼─────┐    ┌────┴────┐     ┌────┴────┐           │
│    │     │     │    │         │     │         │           │
│  ┌─▼─┐ ┌─▼─┐ ┌─▼─┐ ┌─▼─┐ ┌─▼─┐ ┌─▼─┐ ┌─▼─┐ ┌─▼─┐      │
│  │Hyb│ │Col│ │GNN│ │Oau│ │JWT│ │Doc│ │K8s│ │Srv│      │
│  │rid│ │lab│ │   │ │th │ │   │ │ker│ │   │ │les│      │
│  └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘      │
│                                                          │
│                    ┌─────────────┐                       │
│                    │   FUSION    │                       │
│                    │  Secure     │                       │
│                    │  Hybrid     │                       │
│                    └──────┬──────┘                       │
│                           │                              │
│                    ┌──────▼──────┐                       │
│                    │   JUDGE     │                       │
│                    │  Selected   │                       │
│                    └─────────────┘                       │
│                                                          │
│  [Zoom: 75%] [+][−]  [Auto-layout]  [Export]            │
└──────────────────────────────────────────────────────────┘
```

---

## 22. Workflow Animation

### Pipeline Flow Animation

Node hidup bergerak secara real-time.

```
╔══════════════════════════════════════════════════════════════╗
║  Pipeline                                                    ║
║                                                              ║
║  ┌──────┐     ┌──────┐     ┌──────┐     ┌──────┐           ║
║  │Under │────➤│Plan  │────➤│Idea  │────➤│Cross │           ║
║  │stand │     │ning  │     │Gen   │     │Review│           ║
║  └──────┘     └──────┘     └──────┘     └──────┘           ║
║     ✅           ✅           🔄            ⏳               ║
║                                                              ║
║                        ┌──────┐     ┌──────┐               ║
║                   ────➤│Fusion│────➤│Judge │               ║
║                        └──────┘     └──────┘               ║
║                           ⏳            ⏳                   ║
╚══════════════════════════════════════════════════════════════╝
```

### Agent Activity Animation

Saat agent bekerja, tunjukkan aktivitas mereka:

```
Analyst     💭 [████████░░] 80%  "Menganalisis data..."
Engineer    💭 [████░░░░░░] 40%  "Mendesain arsitektur..."
Researcher  💭 [██████████] 100% "Mencari literatur..."
Critic      ⏳ Menunggu giliran...
```

### Transfer Animation

Saat data pindah antar stage:

```
[Analyst] ──➤📦 5 ideas ──➤ [Knowledge Pool]

     ╔══════════════════════╗
     ║  5 IDEAS IN TRANSIT ║  ← animasi kotak bergerak
     ╚══════════════════════╝
```

---

## 23. Komponen UI Lengkap

### Daftar Komponen

| Komponen | Deskripsi |
|---|---|
| **Top Navigation Bar** | Logo, project name, settings, profile, notification |
| **Left Sidebar** | Projects, History, Templates, Agents, Settings |
| **Right Sidebar** | Session stats, memory usage, quick actions |
| **Status Bar** | Pipeline progress, elapsed time, stage indicator |
| **Pipeline Navigator** | Horizontal stage selector dengan status |
| **Workspace Canvas** | Area utama yang berubah sesuai stage |
| **Idea Card** | Card representasi ide dengan metadata |
| **Idea Detail Panel** | Panel expand untuk detail ide |
| **Knowledge Canvas** | Kanvas interaktif untuk idea cards |
| **Cluster Container** | Group visual untuk ide yang tercluster |
| **Fusion Graph** | Visual koneksi antar ide yang difusion |
| **Discussion Thread** | Forum-style post untuk diskusi agent |
| **Confidence Chart** | Line chart perubahan confidence |
| **Deliberation Graph** | Node-edge graph seluruh proses |
| **Agent Dashboard** | Grid status seluruh agent |
| **Tree of Thought** | Pohon reasoning yang bisa di-expand |
| **Mindmap View** | Mindmap interaktif seluruh ide |
| **History List** | Daftar sesi sebelumnya |
| **Replay Controls** | Playback controls untuk replay sesi |
| **Modal** | Detail penuh ide, agent, atau solusi |
| **Tooltip** | Informasi cepat saat hover |
| **Toast Notification** | Notifikasi event penting (agent selesai, error) |

### Component Tree

```
App
├── TopNavigationBar
│   ├── Logo
│   ├── ProjectSelector
│   ├── ModeToggle (Executive | Studio)
│   ├── SettingsButton
│   └── ProfileMenu
├── Layout
│   ├── LeftSidebar
│   │   ├── ProjectList
│   │   ├── HistoryList
│   │   ├── TemplateList
│   │   ├── AgentLibrary
│   │   └── SettingsPanel
│   ├── MainWorkspace
│   │   ├── PipelineNavigator
│   │   │   └── StageNode (x6)
│   │   ├── WorkspaceView
│   │   │   ├── ProblemUnderstandingView
│   │   │   ├── TaskDecompositionView
│   │   │   ├── IdeaGenerationView
│   │   │   │   ├── AgentCard (xN)
│   │   │   │   └── IdeaCard (xN)
│   │   │   ├── KnowledgePoolView
│   │   │   │   ├── Canvas
│   │   │   │   ├── IdeaCard (xN)
│   │   │   │   └── FilterBar
│   │   │   ├── ClusteringView
│   │   │   │   └── ClusterContainer (xN)
│   │   │   ├── FusionView
│   │   │   │   ├── FusionSelector
│   │   │   │   ├── FusionGraph
│   │   │   │   └── SolutionPreview
│   │   │   ├── DiscussionView
│   │   │   │   └── DiscussionPost (xN)
│   │   │   ├── JudgeView
│   │   │   └── FinalOutputView
│   │   ├── IdeaDetailPanel
│   │   └── GraphView
│   │       ├── DeliberationGraph
│   │       ├── TreeOfThought
│   │       └── MindmapView
│   ├── RightSidebar
│   │   ├── SessionStats
│   │   ├── AgentStatusList
│   │   ├── MemoryUsage
│   │   └── QuickActions
│   └── StatusBar
│       ├── PipelineProgress
│       ├── ElapsedTime
│       └── StageIndicator
├── ReplayOverlay
│   ├── ReplayControls
│   ├── ReplayTimeline
│   └── ReplayLog
├── Modals
│   ├── IdeaDetailModal
│   ├── AgentDetailModal
│   ├── FusionWizardModal
│   └── ExportModal
└── Shared
    ├── IdeaCard
    ├── AgentAvatar
    ├── ConfidenceBar
    ├── StatusBadge
    ├── StageNode
    └── LoadingAnimation
```

---

## 24. Aturan Interaksi

### Scroll & Navigasi

| Aturan | Deskripsi |
|---|---|
| **Scroll vertikal** | Konten workspace (jika melebihi viewport) |
| **Scroll horizontal** | Timeline, kanvas, mindmap |
| **Klik stage** | Pindah view ke stage tersebut |
| **Klik ide** | Buka detail panel di bawah/samping |
| **Double-click ide** | Buka modal penuh |
| **Right-click** | Context menu (agent, ide, cluster) |

### Drag & Drop

| Aksi | Hasil |
|---|---|
| **Drag idea card** | Pindah di kanvas |
| **Drag ke cluster** | Masukkan ide ke cluster |
| **Drag ke fusion area** | Tambahkan ide ke fusion |
| **Drag cluster** | Pindah posisi cluster |
| **Drag node graph** | Atur posisi node |

### Keyboard Shortcuts

| Shortcut | Aksi |
|---|---|
| `Space` | Pause/Resume sesi |
| `Esc` | Tutup panel/modal |
| `Ctrl+F` | Search ide |
| `Ctrl+E` | Export current view |
| `Ctrl+H` | Toggle history |
| `1-6` | Navigasi ke stage index |
| `Ctrl+Z` | Undo (jika applicable) |
| `?` | Tampilkan shortcut help |

---

## 25. Filosofi Visual

### Design Tokens

#### Colors

```css
/* Brand */
--ade-primary: #6C5CE7;        /* Ungu — kecerdasan, kreativitas */
--ade-secondary: #00CEC9;      /* Teal — kepercayaan, stabilitas */

/* Status */
--ade-success: #00B894;        /* Hijau — selesai */
--ade-warning: #FDCB6E;        /* Kuning — proses */
--ade-error: #E17055;          /* Merah — error */
--ade-idle: #B2BEC3;           /* Abu-abu — menunggu */

/* Surface */
--ade-bg-dark: #0A0A1A;        /* Background utama — dark theme first */
--ade-bg-card: #14142B;        /* Card background */
--ade-bg-surface: #1E1E3F;     /* Surface */
--ade-border: #2D2D5E;         /* Border */

/* Text */
--ade-text-primary: #FFFFFF;
--ade-text-secondary: #B8B8D4;
--ade-text-muted: #6C6C8A;

/* Agent Colors */
--ade-agent-analyst: #00B894;
--ade-agent-engineer: #0984E3;
--ade-agent-researcher: #FDCB6E;
--ade-agent-critic: #E17055;
--ade-agent-security: #D63031;
--ade-agent-economist: #6C5CE7;
--ade-agent-creative: #FD79A8;
```

#### Typography

```css
--ade-font-heading: 'Inter', sans-serif;
--ade-font-body: 'Inter', sans-serif;
--ade-font-mono: 'JetBrains Mono', monospace;

--ade-text-xs: 0.75rem;    /* 12px */
--ade-text-sm: 0.875rem;   /* 14px */
--ade-text-base: 1rem;     /* 16px */
--ade-text-lg: 1.125rem;   /* 18px */
--ade-text-xl: 1.25rem;    /* 20px */
--ade-text-2xl: 1.5rem;    /* 24px */
--ade-text-3xl: 2rem;      /* 32px */
```

#### Spacing

```css
--ade-space-1: 4px;
--ade-space-2: 8px;
--ade-space-3: 12px;
--ade-space-4: 16px;
--ade-space-5: 20px;
--ade-space-6: 24px;
--ade-space-8: 32px;
--ade-space-10: 40px;
--ade-space-12: 48px;
```

### Style Guide

#### Dark Theme First

ADE Studio menggunakan **dark theme sebagai default** (cocok untuk dashboard dan tampilan teknologi).

```css
body {
  background: var(--ade-bg-dark);
  color: var(--ade-text-primary);
  font-family: var(--ade-font-body);
}
```

#### Glassmorphism untuk Cards

Idea card menggunakan efek glass:

```css
.idea-card {
  background: rgba(20, 20, 43, 0.8);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(45, 45, 94, 0.5);
  border-radius: 12px;
  transition: all 0.2s ease;
}
```

#### Glow Effect untuk Active Elements

```css
.idea-card:hover {
  border-color: var(--ade-primary);
  box-shadow: 0 0 20px rgba(108, 92, 231, 0.3);
  transform: translateY(-2px);
}
```

#### Animasi

- **Transisi stage**: morph + fade (300ms ease)
- **Card muncul**: scale-in + fade (200ms ease)
- **Progress bar**: smooth continuous (linear 1s)
- **Confidence change**: pulse + glow
- **Agent thinking**: subtle pulse on avatar
- **Fusion**: particle merge animation

---

## 26. Tech Stack Saran

### Frontend

| Teknologi | Alasan |
|---|---|
| **React 18+ / Next.js 14+** | Komponen modular, SSR untuk landing, ecosystem besar |
| **TypeScript** | Type safety untuk schema complex |
| **Tailwind CSS** | Utility-first, cepat styling |
| **Framer Motion** | Animasi complex, layout transitions |
| **React Flow** | Graph/node editor untuk deliberasi graph |
| **D3.js** | Confidence chart, data visualization |
| **React DnD** | Drag & drop kanvas ide |
| **Zustand / Jotai** | State management ringan |
| **React Query / SWR** | Data fetching, real-time updates |
| **Next.js API Routes** | Backend API sederhana (opsional) |

### WebSocket / Real-time

| Teknologi | Alasan |
|---|---|
| **Socket.io** | Real-time agent status, live updates |
| **Server-Sent Events** | Alternatif lightweight untuk log streaming |

### Visualization Libraries

| Library | Use Case |
|---|---|
| **React Flow** | Deliberation graph, node-edge view |
| **D3.js** | Confidence timeline, charts |
| **React DnD** | Idea card drag & drop |
| **Cytoscape.js** | Alternatif graph visualization |

### UI Components (optional)

| Library | Use Case |
|---|---|
| **shadcn/ui** | Base komponen UI (dialog, dropdown, dll) |
| **Radix UI** | Accessible primitives |
| **TanStack Table** | Data tables (history, ideas) |

---

> **End of Document** — AI Deliberation Engine (ADE) UI/UX Design Document v1
