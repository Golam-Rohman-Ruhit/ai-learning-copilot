# AI Learning Copilot 🎓

**LLM-based differentiated AI general-education intelligent agent** — NUIST undergraduate capstone project.
*(基于大语言模型的分层分类人工智能通识教育智能体 — 本科毕业设计)*

A runnable, testable, handover-ready web prototype: students get diagnosis → learner profile → cited Q&A → weighted recommendations → task tracking; teachers get resource upload, tag editing, review/approval, and log inspection.

## Architecture

```
                ┌─────────────────────┐     ┌──────────────────────┐
 Teacher ─────► │  Streamlit Teacher  │     │  Streamlit Student   │ ◄───── Student
                │  UI (port 8502)     │     │  UI (port 8501)      │
                └──────────┬──────────┘     └──────────┬───────────┘
                           │        REST (JSON)        │
                           ▼                           ▼
                ┌─────────────────────────────────────────────┐
                │            FastAPI backend (port 8000)       │
                │  auth · qa/ask · quiz · profile · recommend   │
                │  resources/upload · review · tasks · logs     │
                └──────┬──────────────┬───────────────┬────────┘
                       │              │               │
                       ▼              ▼               ▼
                SQLite (users,     ChromaDB        LLM provider chain
                resources, logs,   vector store     deepseek → nvidia → gemini
                profiles)          BGE-M3 embeddings (any OpenAI-compatible key)
```

- **Knowledge base**: tagged course resources (discipline × level × knowledge points), parsed → chunked → vector-indexed with source traceability. Currently **340 resource entries, 61 case tasks, 66k chunks** (open textbooks + 225 papers + generated case bank) — exceeds the brief's 300/60 targets; teachers can add any file **or paste text** with one click (auto-tagging + immediate indexing).
- **Adaptive RAG**: tag-constrained retrieval + level-adaptive prompts + inline citations + evidence-gated abstention
- **Learner profile**: 15-question diagnostic quiz → rule-based profile (level + weak knowledge points)
- **Recommendation**: `S = 0.4P + 0.4K + 0.2D` (discipline fit, knowledge-gap fit, difficulty fit; initial weights for teacher review)

## Quickstart (Windows / Linux)

```bash
# 1. Create a venv and install
python -m venv .venv
.venv/Scripts/activate          # Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure LLM keys — copy .env.example to .env and fill in any free key:
#    DASHSCOPE_API_KEY / GLM_API_KEY / NVIDIA_API_KEY / GEMINI_API_KEY

# 3. Seed the knowledge base (first run downloads the BGE-M3 embedding model)
python scripts/seed_kb.py

# 4. Launch everything (API + both UIs)
python scripts/run_all.py
#    Student UI:  http://127.0.0.1:8501   (any username)
#    Teacher UI:  http://127.0.0.1:8502   (username must start with teacher_)
#    API docs:    http://127.0.0.1:8000/docs
```

## API summary

| Method | Path | Role | Purpose |
|--------|------|------|---------|
| POST | `/auth/login` | anyone | anonymous login → bearer token |
| GET | `/qa/ask` | any | tag-constrained RAG answer with citations / abstention |
| GET | `/quiz/questions` | student | diagnostic questions (answers stripped) |
| POST | `/quiz/submit` | student | score → rule-based profile |
| GET | `/profile` | student | learner profile |
| GET | `/recommendations` | student | weighted top-5 with score breakdown |
| POST | `/tasks/complete` | student | record completion (idempotent), update weak points |
| GET | `/tasks` | student | completion records |
| GET/POST | `/resources`, `/resources/{id}/review` | teacher | upload, list, approve/reject (index on approve) |
| GET | `/logs` | teacher | recent Q&A + activity logs |

## Evaluation (Experiments A / B / C)

```bash
# Experiment A — direct LLM vs baseline RAG vs tag-filtered RAG (64-question testset)
python scripts/eval_qa.py --mode direct
python scripts/eval_qa.py --mode baseline_rag
python scripts/eval_qa.py --mode filtered_rag

# Experiment B — discipline-only vs weighted recommendation (12 simulated profiles)
python scripts/eval_recommendation.py

# Experiment C — functional tests (14 cases: upload, review, cited Q&A, quiz,
# recommendation, task tracking, access control) — already in the suite:
pytest tests/test_api.py -v
```

Raw results and failure cases are retained under `results/`. No accuracy target is imposed; reports analyse causes (missing tags, retrieval misses, generation errors) honestly.

## Testing

```bash
pytest            # 120 tests: unit + integration + API + UI smoke
```

## Repository layout

```
app/
  api/            # FastAPI routers (auth, qa, kb_admin, quiz_profile, logs)
  db/             # SQLAlchemy models, session factory, CRUD
  ingestion/      # PDF/DOCX/PPTX/MD/TXT parsing + chunking
  kb/             # tag dictionary, Chroma vector store (BGE-M3)
  llm/            # provider client (fallback chain) + prompt templates
  profile/        # quiz, rule-based profile, weighted recommender
  rag/            # retrieval (baseline/filtered) + generation
  ui/             # Streamlit student_app.py / teacher_app.py
data/
  seed/           # sample corpus: 30 resources + 6 case tasks (project-authored)
  teacher_materials/  # local-only folder for teacher files + manifest (gitignored)
  eval/           # qa_testset.json (64 Qs), profiles.json (12 simulated)
  quiz_questions.yaml  # 15-question diagnostic bank (v0.1, teacher review)
scripts/          # seed_kb.py, eval_qa.py, eval_recommendation.py, run_all.py
docs/             # deployment, user manual, DB schema, demo script, spec PDF
```

## Explicitly NOT implemented (future work, per brief)

The brief defers these to future cohorts — they are not faked as completed features:
- Expansion to all four discipline groups (schema already accepts new disciplines)
- Hybrid retrieval (BM25 + vectors) and reranking
- Dynamic knowledge tracing
- Standalone project-guidance agent
- Rubric-based formative assessment, class analytics, formal classroom trials

## Handover notes

- No API keys are committed; `.env` is gitignored, `.env.example` documents all variables.
- Teacher-provided course materials stay local (`data/teacher_materials/` is gitignored) to protect course-material copyright.
- Sample corpus is project-authored original content; concepts credited to open sources (e.g. Stull, *Practical Meteorology*, CC BY-NC-SA).
- Set `SECRET_KEY` in `.env` for any deployment beyond local demos.
