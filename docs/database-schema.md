# Database Schema (SQLite)

All tables are created automatically by `app.db.session.init_db` on startup.
Definitions live in `app/db/models.py` (SQLAlchemy).

```
users ───────────┐
  id PK          │ username (unique)
  username ──────┼──────────────────────────────┐
  role           │                              │
  created_at     │                              │
                 │                              │
resources        │  learner_profiles            │
  id PK          │    id PK                     │
  title          │    username (unique) ────────┤
  discipline     │    discipline                │
  level          │    level                     │
  knowledge_pts  │    weak_points (JSON)        │
  resource_type  │    goals (JSON)              │
  source         │    quiz_score                │
  file_path      │    updated_at                │
  status         │                              │
  review_note    │  task_records                │
  chunk_count    │    id PK                     │
  uploaded_by    │    username                  │
  created_at     │    resource_id ──► resources │
  reviewed_at    │    kind                      │
                 │    completed_at              │
quiz_questions   │    UNIQUE(username, resource_id, kind)
  id PK          │                              │
  text           │  qa_logs                     │
  options (JSON) │    id PK                     │
  correct_index  │    username                  │
  knowledge_point│    question                  │
  discipline     │    answer                    │
  level          │    citations (JSON)          │
  order          │    mode                      │
                 │    latency_ms                │
activity_logs    │    abstained                 │
  id PK          │    created_at                │
  username       │
  action         │
  detail (JSON)  │
  created_at     │
```

## Column notes

| Table | Field | Meaning |
|-------|-------|---------|
| resources | `status` | `pending` → `approved` / `rejected`; only `approved` enters the vector store |
| resources | `knowledge_points` | JSON list of tag-dictionary keys (≥1 required) |
| resources | `file_path` | relative path under the project root (`data/uploaded/<id>.<ext>` for uploads) |
| learner_profiles | `level` | `foundation` / `intermediate` / `advanced` (quiz score ≥0.8 → advanced, ≥0.5 → intermediate) |
| learner_profiles | `weak_points` | KPs with quiz correct-ratio < 0.6 (lowest KP if none below); pruned on task completion |
| task_records | UNIQUE | completion is idempotent per (user, resource, kind) |
| qa_logs | `citations` | JSON list of {resource_id, title, chunk_index, text_excerpt} |

## Vector store (Chroma)

Separate from SQLite: collection `knowledge_base` (cosine space), one entry per
chunk with metadata `{resource_id, title, discipline, level, kps (list), status,
chunk_index}`. Chunking: paragraph-aware, 500 chars, 100-char overlap
(`app/ingestion/chunker.py`). Retrieval filters on discipline/level/status and
optionally knowledge points before ranking.
