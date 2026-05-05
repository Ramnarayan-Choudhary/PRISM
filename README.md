# PRISM — Progressive Research Ideation via Structured MCTS

> **Slide-by-slide implementation** of the PRISM architecture presented in  
> *"PRISM: Progressive Research Ideation via Structured MCTS"* (Ramnarayan, 2025).

PRISM moves AI research ideation from one-shot text generation to **state-managed, memory-augmented scientific discovery** using three core contributions:

1. **Tripartite Object** (slide 8) — every MCTS node is a structured `{P, M, E}` triple with 5D per-component scores.
2. **Trajectory Memory** (slides 9-10) — `{last_query, problematic_aspects, action_count}` restores the Markov property.
3. **15D Parallel Validation** (slide 11) — 5 dimensions × 3 components = 15 independent `gpt-4o` calls via `ThreadPoolExecutor`.

---

## Architecture

```
┌────────────────────────── PRISM ─────────────────────────────┐
│                                                               │
│  Frontend (Next.js 14)                                        │
│  ┌──────────┐  ┌─────────────────────────────────────────┐   │
│  │ QuestForm│  │         Quest Detail View               │   │
│  │(new quest│  │  TreeView  │  Radar15D  │ EventStream   │   │
│  │  form)   │  │  (MCTS SVG)│(15 spokes) │ (SSE tail)    │   │
│  └────┬─────┘  └────────────────────────────────────────┘   │
│       │ POST /api/quests          GET /api/quests/{id}/events │
│       ▼                                                       │
│  Backend (FastAPI + SSE)                                      │
│  ┌────────────────────────────────────────────────────────┐  │
│  │               MCTS 5-Step Loop (slide 12)              │  │
│  │  ① Init  ② Select/UCT  ③ Expand  ④ Eval15D  ⑤ Backprop│  │
│  ├────────────────────────────────────────────────────────┤  │
│  │  Agents: ProblemAgent │ MethodAgent │ ExperimentAgent  │  │
│  │          RetrievalAgent (Semantic Scholar)             │  │
│  ├────────────────────────────────────────────────────────┤  │
│  │  Validators: 15 × ThreadPoolExecutor calls (gpt-4o)   │  │
│  ├────────────────────────────────────────────────────────┤  │
│  │  State:  TripartiteObject │ TrajectoryMemory │ MetaState│ │
│  └────────────────────────────────────────────────────────┘  │
│                     OpenAI gpt-4o API                        │
└───────────────────────────────────────────────────────────────┘
```

---

## Slide-to-code mapping

| Slide | Concept | Code |
|-------|---------|------|
| 4 | IRIS fatal flaw — raw text as state | Replaced by `TripartiteObject` in `backend/prism/state/tripartite.py` |
| 5 | ResearchAgent fatal flaw — implicit state | Eliminated by typed `ComponentState` + schema enforcement |
| 8 | Tripartite Object JSON schema | `backend/prism/state/tripartite.py` — exact field match |
| 9 | Markov violation | `backend/prism/state/memory.py:TrajectoryMemory` |
| 10 | Trajectory Memory fix | `RetrievalAgent._dedupe()` + `memory.is_duplicate_query()` |
| 11 | 15D ThreadPoolExecutor | `backend/prism/validators/parallel.py:evaluate_15d()` |
| 12 | 5-step MCTS loop | `backend/prism/mcts/tree.py:MCTS` |
| 13 | Empirical results (8.4 → 8.9) | Reproduced via `examples/run_basic.sh` with `--depth 3` |

---

## Quick start

### Prerequisites

- Python 3.12+
- Node.js 20+
- An `OPENAI_API_KEY`

### 1 — Clone & configure

```bash
cd /path/to/PRISM
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2 — Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e .

# Run unit tests (should print "11 passed")
pytest -q

# Start the API server
uvicorn prism.server:app --reload
# → http://127.0.0.1:8000
```

### 3 — Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

Open `http://localhost:3000`, enter a seed topic, hit **Start Quest**, and watch the live MCTS tree populate.

### 4 — CLI (headless)

```bash
cd backend
python -m prism.cli run \
  --topic "low-resource code generation for scientific Python" \
  --rollouts 4 \
  --depth 3
```

Discovery Pack is written to `results/<quest_id>/discovery_pack.md`.

### 5 — Smoke test

```bash
bash examples/run_basic.sh "protein binding affinity prediction"
```

---

## Repo layout

```
PRISM/
├── backend/
│   ├── prism/
│   │   ├── state/          # TripartiteObject, ComponentState, TrajectoryMemory, MetaState
│   │   ├── mcts/           # 5-step loop, UCT, action selector, PRISMNode
│   │   ├── validators/     # 15D parallel evaluation (ThreadPoolExecutor)
│   │   ├── agents/         # Problem / Method / Experiment / Retrieval agents
│   │   ├── llm/            # gpt-4o client + prompts.yaml (single source of truth)
│   │   ├── pipeline/       # Quest runner + Discovery Pack builder
│   │   ├── utils/          # JSON repair, structured logger, IO
│   │   ├── server.py       # FastAPI + SSE endpoints
│   │   └── cli.py          # Typer CLI
│   └── tests/              # 11 unit tests (schema, parallelism, MCTS loop)
├── frontend/
│   ├── app/
│   │   ├── page.tsx        # New quest form
│   │   └── quests/[id]/    # Live quest view (tree + radar + events)
│   ├── components/
│   │   ├── TreeView.tsx    # SVG MCTS tree
│   │   ├── TripartiteCard.tsx  # P/M/E detail panels
│   │   ├── Radar15D.tsx    # 15-spoke radar chart
│   │   ├── TrajectoryMemoryPanel.tsx
│   │   └── EventStream.tsx # Live SSE feed
│   └── lib/api.ts          # Typed fetch wrappers
├── config/default.yaml     # All tuneable hyperparameters
├── examples/
│   ├── seed_topics.json    # 5 ready-to-run topics (AI / Bio / Physics / CS / Math)
│   └── run_basic.sh        # End-to-end headless smoke test
└── results/                # Quest artifacts (gitignored)
```

---

## Configuration

All MCTS hyperparameters live in `config/default.yaml`:

```yaml
mcts:
  n_rollouts: 4
  max_depth: 3
  c_uct: 1.414          # sqrt(2) — classic UCT
  discount_factor: 0.9
  max_action_count: 3   # trajectory memory cap per action

dim_weights:
  novelty: 1.0
  feasibility: 1.0
  clarity: 0.5
  grounding: 1.0
  impact: 1.0
```

Override on the CLI:

```bash
python -m prism.cli run --topic "..." --rollouts 8 --depth 4 --c-uct 1.2
```

---

## Backend API

| Route | Method | Description |
|-------|--------|-------------|
| `/api/quests` | `POST` | Create quest → returns `quest_id` |
| `/api/quests` | `GET` | List all quests |
| `/api/quests/{id}` | `GET` | Tree snapshot + best node |
| `/api/quests/{id}/run` | `POST` | Start MCTS rollouts (background task) |
| `/api/quests/{id}/events` | `GET` (SSE) | Live MCTS step events |
| `/api/quests/{id}/pack` | `GET` | Discovery Pack markdown |

---

## Verification checklist

Run these to confirm the three PPT contributions are working:

```bash
# 1. 15D parallelism: 15 mocked calls finish in <0.8s (vs 1.5s serial)
pytest backend/tests/test_parallel_validators.py -v

# 2. MCTS loop: selection → expansion → backprop mutates scores correctly
pytest backend/tests/test_mcts_loop.py -v

# 3. Markov fix: duplicate query is mutated before being sent to S2
#    (visible in test_tripartite.py::test_duplicate_query_deduplication)
pytest backend/tests/test_tripartite.py -v

# 4. Empirical improvement: run depth-0 vs depth-3, compare 15D means
python -m prism.cli run --topic "neural architecture search" --rollouts 4 --depth 0
python -m prism.cli run --topic "neural architecture search" --rollouts 4 --depth 3
# Expect mean to climb from ~mid-range toward 8.5+
```

---

## Reused code

| Origin | Primitive reused | Where in PRISM |
|--------|-----------------|----------------|
| IRIS `mcts/tree.py` | UCT math, backprop shape | `prism/mcts/uct.py`, `prism/mcts/tree.py` |
| IRIS `mcts/node.py` | `record_action`, `get_memory_context` | `prism/state/memory.py` |
| IRIS `agents/base.py` | `_extract_json_data` fallbacks | `prism/utils/json_repair.py` |
| ResearchAgent `agents/base.py` | LLM-driven JSON repair loop | `prism/utils/json_repair.py` |
| ResearchAgent `evaluation.py` | 5-dim rubric language, low-score selection | `prism/validators/dimensions.py` |
| ResearchAgent validation agent | `ThreadPoolExecutor` dispatch pattern | `prism/validators/parallel.py` |

---

## License

MIT
