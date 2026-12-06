# AI Learning Copilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a runnable, testable, handover-ready web prototype of an LLM-based differentiated AI general-education agent (student Q&A + diagnosis + recommendation + task tracking; teacher upload/review/logs) per the NUIST capstone brief.

**Architecture:** FastAPI REST backend over SQLite (SQLAlchemy) for metadata/logs, ChromaDB persistent vector store with local BGE-M3 embeddings for the knowledge base, a provider-abstracted OpenAI-compatible LLM client for generation, and two Streamlit apps (student / teacher) sharing the REST API. Simple Python workflows only — no LangGraph, no fine-tuning, no multi-agent.

**Tech Stack:** Python 3.14 (venv already at project root), FastAPI + Uvicorn, Streamlit, SQLAlchemy 2.x, ChromaDB, sentence-transformers (BGE-M3), httpx, pydantic-settings, pytest, PyMuPDF/python-docx/python-pptx (parsing). RTX 3060 6GB available for embeddings (CPU fallback).

**Spec:** `C:\Users\Asus\Desktop\thesis\Introduction to undergraduate graduation design（20261129）.pdf` (bilingual brief). This plan argues from it; the PDF travels with the repo (copied to `docs/spec/`).

## Global Constraints

- Pilot disciplines: `meteorology-geoscience` and `information-engineering`; levels: `foundation`, `intermediate`, `advanced` (基础/提高/拓展). Schema must accept arbitrary new disciplines (4-group extension reserved, not built).
- Seed KB: ≥30 resource entries, ≥6 case tasks, both disciplines × 3 levels represented; every entry has tag dictionary, source, review status.
- Recommendation score: `S = 0.4*P + 0.4*K + 0.2*D`, all normalized 0–1; weights configurable in `config.yaml` — documented as initial teacher-review values, never claimed optimal.
- RAG must abstain ("cannot reliably answer") when evidence is insufficient.
- English-first UI; knowledge-base materials keep their original language; tests include English/cross-language queries.
- Anonymous test accounts only; no real student sensitive data anywhere in code, seeds, or tests.
- No API keys in the handover: `.env` gitignored, `.env.example` committed with placeholders.
- Functions <50 lines, files <800 lines, nesting ≤4, immutable patterns, explicit error handling (ECC rules).
- Git: conventional commits; CI on GitHub Actions must be green before handover.

## Review Focus

1. Question with no matching evidence → abstain message, never a hallucinated answer. (Task 9)
2. English question against Chinese-material chunks → BGE-M3 cross-lingual retrieval must return the source; citation shows original-language text. (Task 8/9)
3. Unreviewed/pending resource must never appear in Q&A citations or recommendations — `status=approved` filter enforced at retrieval AND recommendation. (Task 8/11)
4. Foundation-level student with discipline A must never be recommended advanced discipline-B resources when in-scope alternatives exist; metadata filter must be exact, not best-effort. (Task 8/11)
5. Corrupt/unsupported upload must fail cleanly with a named error and no partial index state; repeated task-completion must be idempotent. (Task 3/12)
6. Student calling teacher-only endpoints → 403; unauthenticated → 401; teacher cannot act as anonymous student. (Task 12)

---

## Phase 0 — Foundation

### Task 1: Project scaffold, config, CI

**Files:**
- Create: `requirements.txt`, `.env.example`, `.gitignore`, `config.yaml`, `app/__init__.py`, `app/config.py`, `app/logging_config.py`, `.github/workflows/ci.yml`, `README.md` (stub), copy spec PDF to `docs/spec/`
- Init: git repo + GitHub private repo `thesis-ai-learning-copilot` via `gh repo create` on account Golam-Rohman-Ruhit

**Interfaces:**
- Produces: `app.config.Settings` (pydantic-settings) with fields `llm_provider` ("qwen"|"deepseek"|"glm"|"nvidia"|"generic"), `llm_base_url`, `llm_api_key`, `llm_model`, `embedding_device` ("auto"), `db_path`, `chroma_path`, `abstain_threshold` (0.30), `rec_weights` {P:0.4, K:0.4, D:0.2}, `quiz_level_thresholds` {advanced:0.8, intermediate:0.5}; loads `.env` + `config.yaml` (env wins). Missing `llm_api_key` → error only when generation is invoked, not at import.

- [ ] **Step 1: Write failing tests** — `tests/test_config.py`: `test_settings_defaults` (defaults above), `test_env_overrides_yaml`, `test_missing_key_ok_at_import`, `test_gitignore_has_env`
- [ ] **Step 2: Run, verify FAIL** (`pytest tests/test_config.py -v`)
- [ ] **Step 3: Implement** `app/config.py` per Interfaces; scaffold venv deps: `pip install fastapi uvicorn streamlit sqlalchemy chromadb sentence-transformers httpx pydantic-settings pytest pytest-cov python-multipart pymupdf python-docx python-pptx pyyaml`
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `chore: scaffold project, config, CI`

### Task 2: Database layer

**Files:**
- Create: `app/db/models.py`, `app/db/session.py`, `app/db/crud.py`
- Test: `tests/test_db.py`

**Interfaces:**
- Produces SQLAlchemy models:
  - `User(id, username unique, role: "student"|"teacher", created_at)`
  - `Resource(id, title, discipline, level, knowledge_points JSON list, resource_type, source, file_path, status: "pending"|"approved"|"rejected", review_note, chunk_count, uploaded_by, created_at, reviewed_at)`
  - `QuizQuestion(id, text, options JSON, correct_index, knowledge_point, discipline, level, order)`
  - `LearnerProfile(id, username fk unique, discipline, level, weak_points JSON, goals JSON, quiz_score, updated_at)`
  - `TaskRecord(id, username, resource_id, kind: "case"|"resource", completed_at, unique(username,resource_id,kind))`
  - `QALog(id, username, question, answer, citations JSON, mode, latency_ms, abstained, created_at)`
  - `ActivityLog(id, username, action, detail JSON, created_at)`
- Produces CRUD: `create_user`, `get_or_create_user`, `upsert_profile`, `add_task_record` (idempotent), `list_resources(status=None, discipline=None)`, `set_resource_status`, `add_qa_log`, `add_activity_log`

- [ ] **Step 1: Write failing tests** — `tests/test_db.py`: roundtrip each model; `test_task_record_idempotent` (second add → still 1 row); `test_resource_status_transitions` (pending→approved→rejected); `test_profile_upsert`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** models + session + CRUD (SQLite, `check_same_thread=False`, session-per-request)
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: sqlite models and CRUD`

## Phase 1 — Knowledge Base (Task 1 of brief)

### Task 3: Document parsing & chunking

**Files:**
- Create: `app/ingestion/parsers.py`, `app/ingestion/chunker.py`
- Test: `tests/test_ingestion.py`

**Interfaces:**
- Consumes: `Settings`
- Produces: `parse_document(path: Path) -> str` (dispatch by extension: `.pdf` PyMuPDF, `.docx` python-docx, `.pptx` python-pptx, `.md/.txt` utf-8 with errors="replace"); raises `IngestionError(msg)` on empty/corrupt/unsupported
- Produces: `chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]` (split by paragraph then pack by ~chars, never exceed chunk_size+overlap; returns list of non-empty chunks preserving order)

- [ ] **Step 1: Write failing tests** — `tests/test_ingestion.py`: `test_parse_txt_md`, `test_parse_pdf_returns_text` (fixture: 1-page PDF generated with PyMuPDF in test), `test_parse_corrupt_pdf_raises_ingestion_error`, `test_unsupported_ext_raises`, `test_chunk_sizes_respected`, `test_chunk_overlap_preserves_context` (adjacent chunks share overlap tail/head), `test_chunk_empty_returns_empty`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** parsers + chunker
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: document parsing and chunking`

### Task 4: Tag dictionary & validation

**Files:**
- Create: `app/kb/tags.py`, `data/tag_dictionary.yaml`
- Test: `tests/test_tags.py`

**Interfaces:**
- Produces: `TAG_DICT` loaded from yaml: `{discipline: {level: [knowledge_points]}}`; seed values:
  - meteorology-geoscience: foundation [`atmosphere-basics`, `weather-observation`, `climate-zones`], intermediate [`atmospheric-physics`, `synoptic-patterns`, `numerical-prediction-basics`], advanced [`ensemble-forecasting`, `radar-satellite-analysis`]
  - information-engineering: foundation [`python-basics`, `data-structures`, `intro-to-ai`], intermediate [`machine-learning-basics`, `neural-networks`, `data-preprocessing`], advanced [`transformers`, `rag-systems`, `model-evaluation`]
- Produces: `validate_tags(discipline, level, knowledge_points) -> (ok: bool, errors: list[str])` — rejects unknown discipline/level, warns (not errors) on unknown knowledge point

- [ ] **Step 1: Write failing tests** — `tests/test_tags.py`: `test_unknown_discipline_rejected`, `test_unknown_level_rejected`, `test_unknown_kp_warns_not_rejects`, `test_seed_dict_covers_2x3` (2 disciplines × 3 levels)
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** tags module + yaml
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: tag dictionary and validation`

### Task 5: Vector store (Chroma) with metadata filtering

**Files:**
- Create: `app/kb/vector_store.py`
- Test: `tests/test_vector_store.py` (uses a temp Chroma path; embeddings stubbed with a deterministic `FakeEmbeddings` for speed)

**Interfaces:**
- Produces: `VectorStore` class:
  - `__init__(settings)` — persistent client, collection `kb`, embedding function BGE-M3 (`BAAI/bge-m3` via sentence-transformers; `device` auto GPU→CPU; model cached at module level)
  - `add_chunks(resource_id, title, discipline, level, kps, status, chunks) -> int` (metadata per chunk: resource_id, title, discipline, level, kps joined string, status, chunk_index)
  - `search(query, discipline=None, level=None, kps=None, k=5, approved_only=True) -> list[ChunkHit]` where `ChunkHit = {chunk_id, text, score, metadata}`; Chroma `where` built from non-None filters + `status=approved` when approved_only
  - `delete_resource(resource_id)`
- Note: Chroma cosine distance → convert to similarity score 1 − distance.

- [ ] **Step 1: Write failing tests** — `tests/test_vector_store.py`: `test_add_and_search_roundtrip`, `test_discipline_filter_excludes_other` (add 2 disciplines, search filtered → only A chunks), `test_approved_only_filters_pending`, `test_delete_resource_removes_chunks`, `test_empty_result_when_no_match` (search gibberish with threshold → low scores)
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** vector_store
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: chroma vector store with metadata filtering`

### Task 6: Seed corpus (30 resources, 6 case tasks)

**Files:**
- Create: `scripts/seed_kb.py`, `data/seed/` (open-licensed materials — teacher materials replace these later), `data/seed/manifest.json`
- Test: `tests/test_seed.py`

**Interfaces:**
- Produces: `seed_kb(settings, reset: bool = False) -> SeedReport{n_resources, n_cases, per_discipline_level_counts}` — reads `manifest.json` (list of {file, title, discipline, level, knowledge_points, resource_type, source, case: bool}), parses + chunks + indexes each, creates `Resource` rows with `status="approved"` and `source` attribution; idempotent (skips already-seeded titles unless reset)
- Seed content: open-license excerpts — e.g., Roland Stull *Practical Meteorology* chapters (CC BY-NC-SA), MIT/Stanford open course notes for AI/ML topics, 6 authored case tasks (e.g., "Interpret a weather map", "Build a k-NN classifier"). ≥30 entries, ≥6 cases, both disciplines × 3 levels each ≥4 entries.

- [ ] **Step 1: Write failing tests** — `tests/test_seed.py`: `test_seed_counts` (≥30 resources, ≥6 cases, every discipline×level ≥4), `test_seed_idempotent` (run twice → same counts), `test_all_seeded_resources_approved`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** manifest + seed script + sample materials
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: seed knowledge base (30 resources, 6 case tasks)`

## Phase 2 — Adaptive RAG (Task 2 of brief)

### Task 7: LLM provider client

**Files:**
- Create: `app/llm/client.py`, `app/llm/prompts.py`
- Test: `tests/test_llm_client.py` (httpx mocked)

**Interfaces:**
- Consumes: `Settings`
- Produces: `generate_chat(messages: list[dict], temperature=0.2, max_tokens=1024, timeout_s=60.0) -> str` — POST `{base_url}/chat/completions` with `Authorization: Bearer`; provider presets: qwen `https://dashscope.aliyuncs.com/compatible-mode/v1` (model default `qwen-plus`), deepseek `https://api.deepseek.com/v1` (`deepseek-chat`), glm `https://open.bigmodel.cn/api/paas/v4` (`glm-4-flash`), nvidia `https://integrate.api.nvidia.com/v1`, generic = base_url from env; retries (2, exponential backoff) on 429/5xx; raises `LLMError` on timeout/4xx with provider name in message
- Produces in prompts: `build_qa_prompt(question, level, context_blocks, language_hint)` and `ABSTAIN_MESSAGE = "I cannot reliably answer this question based on the available course materials."` (bilingual)

- [ ] **Step 1: Write failing tests** — `tests/test_llm_client.py` (respx or httpx MockTransport): `test_provider_url_from_settings`, `test_retries_on_429`, `test_llm_error_on_401`, `test_prompt_includes_context_and_level`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** client + prompts
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: provider-abstracted LLM client`

### Task 8: Retrieval service (baseline + filtered)

**Files:**
- Create: `app/rag/retrieval.py`
- Test: `tests/test_retrieval.py` (FakeVectorStore injected)

**Interfaces:**
- Consumes: `VectorStore`
- Produces: `retrieve(store, question, discipline, level, kps=None, k=5, mode="filtered") -> list[ChunkHit]`; `mode="baseline"` ignores discipline/level/kps (vanilla vector RAG for Experiment A); `mode="filtered"` applies them (tag-constrained RAG)

- [ ] **Step 1: Write failing tests** — `tests/test_retrieval.py`: `test_baseline_ignores_filters`, `test_filtered_applies_discipline_level`, `test_kp_join_matches_any` (question matching one weak KP returns its chunks)
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** retrieval
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: retrieval service with baseline and filtered modes`

### Task 9: RAG generation, citations, abstention

**Files:**
- Create: `app/rag/generator.py`
- Test: `tests/test_generator.py` (fake store + fake LLM)

**Interfaces:**
- Consumes: `retrieve`, `generate_chat`, `Settings.abstain_threshold`
- Produces: `answer_question(store, llm, question, discipline, level, kps=None, k=5) -> QAResult{text, citations: list[Citation{resource_id, title, chunk_index, text_excerpt}], abstained: bool, evidence_score: float, mode: str, latency_ms: float}`
  - Evidence rule: `evidence_score = mean(top-3 similarity)`; if no chunks OR `evidence_score < abstain_threshold` → abstained=True, text=ABSTAIN_MESSAGE, citations=[]
  - Citations: only chunks actually passed into the prompt, with title + chunk index; prompt instructs model to answer in the question's language, cite as `[1]`, `[2]` inline
  - Level-adaptive prompt: foundation → "explain simply, define terms, use analogies"; intermediate → "standard course explanation"; advanced → "rigorous, connect to related concepts"

- [ ] **Step 1: Write failing tests** — `tests/test_generator.py`: `test_abstain_when_no_chunks`, `test_abstain_when_low_evidence` (fake store returns score 0.05, threshold 0.30), `test_answer_includes_citations_only_from_context`, `test_prompt_varies_by_level` (capture LLM input, assert keyword per level), `test_latency_recorded`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** generator
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: RAG generation with citations and abstention`

## Phase 3 — Profile & Recommendation (Task 3 of brief)

### Task 10: Diagnostic quiz + rule-based learner profile

**Files:**
- Create: `app/profile/quiz.py`, `data/quiz_questions.yaml` (10–15 questions, marked v0.1 for teacher review)
- Test: `tests/test_quiz.py`

**Interfaces:**
- Produces: `get_quiz_questions(discipline) -> list[QuizQuestion]` (per-discipline subset, at least 10)
- Produces: `score_quiz(answers: list[{question_id, selected_index}]) -> QuizResult{score, per_kp_correct: {kp: n_correct}, per_kp_total: {kp: n_total}}`
- Produces: `build_profile(username, discipline, goals, quiz_result) -> LearnerProfile` rules: `score ≥ 0.8 → advanced; ≥ 0.5 → intermediate; else foundation`; `weak_points = kps with correct/total < 0.6` (at least the lowest-scoring kp if none below); unanswered questions count as wrong; no quiz taken → level=foundation, weak_points=[]

- [ ] **Step 1: Write failing tests** — `tests/test_quiz.py`: `test_level_thresholds_boundaries` (0.79→intermediate, 0.80→advanced, 0.49→foundation), `test_weak_points_rule`, `test_unanswered_counts_wrong`, `test_empty_quiz_returns_foundation`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** quiz + yaml (draft 15 questions: 8 info-eng, 7 meteo)
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: diagnostic quiz and rule-based profile`

### Task 11: Weighted recommender (S = 0.4P + 0.4K + 0.2D)

**Files:**
- Create: `app/profile/recommender.py`
- Test: `tests/test_recommender.py` (pure function, fixture resources)

**Interfaces:**
- Consumes: `Settings.rec_weights`, `Level` ordering
- Produces: `recommend(profile, resources: list[Resource], n=5) -> list[ScoredResource{resource, score, breakdown{p,k,d}}]` where:
  - `P = 1.0` if resource.discipline == profile.discipline else `0.0`
  - `K = |resource.kps ∩ profile.weak_points| / |profile.weak_points|` (0 if weak_points empty)
  - `D = 1 − |rank(profile.level) − rank(resource.level)| / 2` with rank {foundation:0, intermediate:1, advanced:2}
  - `S = 0.4P + 0.4K + 0.2D`; sort desc; exclude rejected/pending resources (caller filters, recommender asserts)
  - Weighted vs discipline-only baseline is `S = P` (for Experiment B comparison)
- Produces: `update_profile_after_task(profile, completed_resource) -> profile'` — remove completed resource's kps from weak_points if now covered (immutable: return new profile)

- [ ] **Step 1: Write failing tests** — `tests/test_recommender.py`: `test_formula_exact_values` (hand-computed fixture: profile {discipline:A, level:foundation, weak_points:[kp1,kp2]}, resources → assert exact S and breakdown), `test_discipline_mismatch_scores_low`, `test_difficulty_penalty_max_at_two_levels`, `test_weak_points_empty_k_zero`, `test_excludes_non_approved`, `test_weights_from_config`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** recommender
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: weighted recommender S=0.4P+0.4K+0.2D`

## Phase 4 — System (Task 4 of brief)

### Task 12: FastAPI backend (Experiment C target)

**Files:**
- Create: `app/main.py`, `app/api/auth.py`, `app/api/qa.py`, `app/api/kb_admin.py`, `app/api/quiz_profile.py`, `app/api/logs.py`, `app/security.py`
- Test: `tests/test_api.py` (TestClient, temp DB + fake store)

**Interfaces:**
- Produces REST endpoints:
  - `POST /auth/login {username}` → `{token}` (anonymous; creates user if new; role from username prefix `teacher_` else student)
  - `GET /qa/ask?question=&discipline=&level=` (student) → `QAResult` JSON; logs `QALog`
  - `GET /quiz/questions?discipline=` → questions without correct answers
  - `POST /quiz/submit {answers, discipline, goals}` → profile summary (upserts)
  - `GET /profile` (student) → profile
  - `GET /recommendations` (student) → `ScoredResource[]`
  - `GET /resources?discipline=&status=` (teacher) / `POST /resources/upload` multipart (teacher) → pending Resource; indexing deferred to approval
  - `POST /resources/{id}/review {status, note}` (teacher) → on approve: index chunks into store (atomic: DB commit first, then index; on index failure → revert status with note)
  - `POST /tasks/complete {resource_id}` (student) → updates weak points
  - `GET /logs` (teacher) → recent QALog/ActivityLog
- Produces `app/security.py`: `require_role(role)` dependency — token signed (itsdangerous `URLSafeTimedSerializer`), 401 on bad token, 403 on wrong role
- Global: log every mutation to `ActivityLog`

- [ ] **Step 1: Write failing tests** — `tests/test_api.py` (the ≥10 functional cases of Experiment C): `test_login_creates_student`, `test_login_teacher_role`, `test_upload_requires_teacher` (student → 403), `test_upload_pending_not_searchable` (approve then searchable), `test_qa_returns_citations`, `test_qa_abstains_no_kb`, `test_quiz_submit_updates_profile`, `test_recommendations_ranked`, `test_task_complete_idempotent`, `test_logs_teacher_only`, `test_bad_token_401`, `test_review_reject_never_indexed`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** routers + security + main
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: fastapi backend with role-based access control`

### Task 13: Streamlit student app

**Files:**
- Create: `app/ui/student_app.py`
- Test: `tests/test_ui_smoke.py` — launches `streamlit run` subprocess, asserts HTTP 200 on health page, kills process

**Interfaces:**
- Consumes: REST API via `httpx` client (`API_BASE` from env, default `http://127.0.0.1:8000`)
- Pages (sidebar nav): Login (anonymous username) → **Ask** (question box, discipline selector, level auto from profile, answer + numbered citations + abstain notice) → **Diagnostic Quiz** (radio options, submit → profile summary with level + weak points) → **Recommendations** (cards: title, tags, score breakdown) → **My Tasks** (list, complete buttons, completion state)
- English UI labels only; bilingual content untouched

- [ ] **Step 1: Write failing smoke test** (health endpoint via `streamlit` headless)
- [ ] **Step 2–4: Run FAIL→ implement → PASS**
- [ ] **Step 5: Commit** `feat: student streamlit app`

### Task 14: Streamlit teacher app

**Files:**
- Create: `app/ui/teacher_app.py`
- **Interfaces:** Login (`teacher_*`) → **Upload** (file uploader + discipline/level/KP multi-select + title/source → posts multipart) → **Review queue** (pending resources with tags, approve/reject + note) → **Resources** (filterable table, tag edit via review) → **Logs** (recent QALog + ActivityLog table)

- [ ] **Step 1: Write failing smoke test**
- [ ] **Step 2–4: Run FAIL → implement → PASS**
- [ ] **Step 5: Commit** `feat: teacher streamlit app`

## Phase 5 — Evaluation (Task 5 of brief)

### Task 15: Evaluation scripts (Experiments A/B/C)

**Files:**
- Create: `scripts/eval_qa.py`, `scripts/eval_recommendation.py`, `scripts/metrics.py`, `data/eval/qa_testset.json` (60–100 questions: 2 disciplines × 3 levels + ≥8 unanswerable, teacher-reviewable), `data/eval/profiles.json` (12 simulated profiles), `data/eval/teacher_labels.json`, `results/` output
- Test: `tests/test_metrics.py`

**Interfaces:**
- Produces `scripts/metrics.py`: `recall_at_k(pred_ids, gold_ids, k=5)`, `precision_at_k(pred_ids, relevant_ids, k=5)`, `citation_accuracy(answer, gold_sources)`, `mean_latency(times)`
- `eval_qa.py --mode {direct|baseline_rag|filtered_rag}`: runs the full testset through one mode with fixed model + fixed prompts, writes `results/expA_<mode>.json` + `results/expA_report.md` (per-mode: correctness, citation accuracy, mean latency; per-mode Recall@5 where gold chunks labeled; retain raw results + failure cases; no accuracy target imposed — report honestly)
- `eval_recommendation.py`: runs 12 simulated profiles × 2 baselines (discipline-only `S=P` vs weighted) → `Precision@5` vs teacher labels, per-case output
- Experiment C = the Task 12 pytest suite (≥10 cases) + manual fix log template `docs/evaluation/expC_cases.md`

- [ ] **Step 1: Write failing tests** — `tests/test_metrics.py`: `test_recall_at_5` (known fixtures), `test_precision_at_5`, `test_citation_accuracy`
- [ ] **Step 2: Run, verify FAIL**
- [ ] **Step 3: Implement** metrics + eval scripts + testset/profiles/labels
- [ ] **Step 4: Run, verify PASS**
- [ ] **Step 5: Commit** `feat: reproducible evaluation scripts (experiments A/B/C)`

## Phase 6 — Handover & Thesis

### Task 16: Handover package

**Files:**
- Create: `docs/deployment.md` (venv setup, config, run API + 2 UIs, Windows + Linux), `docs/user-manual.md` (student + teacher walkthrough), `docs/database-schema.md` (ERD text + table docs), `docs/evaluation/` (reports), `docs/demo-script.md` (3–5 min video storyboard), `README.md` (full: architecture diagram ASCII, quickstart, API summary, limitations/待开发 list — hybrid retrieval, reranking, 4 discipline groups, knowledge tracing, project-guidance agent, class analytics all explicitly marked future work), `scripts/run_all.py` (one-command dev launcher)
- `pip freeze > requirements.lock.txt`; verify `.env` absent from git history

- [ ] **Step 1:** Write docs from the working system (no tests; review-gate: `code-reviewer` agent pass)
- [ ] **Step 2:** `gh repo create` push, CI green, tag `v1.0.0`
- [ ] **Step 3: Commit** `docs: handover package`

### Task 17: Thesis (毕业论文)

**Files:**
- Create: `thesis/` outline: 需求分析 (ch1), 相关技术 (ch2), 系统设计 (ch3), 算法实现 — 标签约束RAG + 画像推荐 (ch4), 实验与结果 (ch5), 总结与展望 (ch6)
- **Blocked on user inputs:** NUIST thesis template file + language (Chinese/English) + supervisor's rubric. Content is drafted from the working system + experiment results (no fabricated numbers; raw results retained).

## Self-Review Notes

- Spec coverage: Tasks 1–5 of brief ↔ Phases 1–5; final deliverables list ↔ Task 16; deferred items listed in README as future work. ✓
- Review Focus items each pinned to a task above (9, 8/9, 8/11, 8/11, 3/12, 12). ✓
- Type consistency: `ChunkHit`, `QAResult`, `ScoredResource`, `LearnerProfile` defined once in their producing task and consumed by name. ✓
- Open inputs to resolve with user before/during execution: LLM provider + key, teacher course materials (vs open-license seed corpus), thesis language/template. Defaults chosen: qwen provider, seed corpus, Chinese thesis. ✓

## Execution Notes

- **Locked decisions (2026-12-06, user-confirmed):** LLM provider = **Qwen free tier** (DashScope, `qwen-plus`; deepseek/glm/nvidia/generic remain configurable); corpus = open-license samples first, teacher materials swapped in later; thesis = Chinese body + English abstract, **deferred until the project is complete**; execution = native inline (superpowers:executing-plans). GitHub: private repo `ai-learning-copilot` on account Golam-Rohman-Ruhit; all work on branch `feat/capstone-prototype`, main holds scaffold until handover merge.
- The brief's 16-week schedule is compressed into the task order above; milestone gates (searchable KB → Q&A demo → frozen MVP → evaluation) map to Phases 1, 2, 4, 5.
- If progress lags, per the brief drop order: reranking (already deferred), elaborate UI (Streamlit minimal), standalone project guidance (already deferred).
- Materials gate: if teacher materials arrive after Phase 1, re-run `scripts/seed_kb.py` with the real corpus — pipeline is corpus-agnostic.

