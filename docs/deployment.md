# Deployment Guide

## Prerequisites

- Python 3.12+ (developed on 3.14)
- ~4 GB free disk (BGE-M3 embedding model ~2.2 GB on first seed)
- NVIDIA GPU optional (RTX 3060 6GB used in development; CPU fallback automatic)
- Network access to the LLM provider (or a configured proxy)

## Install

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
```

Exact tested versions: see `requirements.lock.txt`.

## Configuration

1. `cp .env.example .env` (Windows: `copy .env.example .env`)
2. Fill at least one API key — the fallback chain tries providers in order
   `deepseek → nvidia → gemini → glm` (configurable in `config.yaml`; the
   default provider is deepseek-chat). Each request is attempted over the
   system proxy first, then directly, so mixed networks work.

```
DEEPSEEK_API_KEY=sk-...      # DeepSeek (pay-as-you-go, very cheap)
DASHSCOPE_API_KEY=sk-...     # Qwen / Alibaba Cloud Model Studio (free quota)
GLM_API_KEY=...              # Zhipu AI (free tier)
NVIDIA_API_KEY=nvapi-...     # NVIDIA NIM (free credits)
GEMINI_API_KEY=...           # Google AI Studio (free tier)
```

3. Optional overrides in `config.yaml` or env: `abstain_threshold` (0.30),
   `rec_weights` {P,K,D}, `quiz_level_thresholds`, `LLM_PROVIDER`,
   `SECRET_KEY` (set this for anything beyond a local demo).

## Seed the knowledge base

```bash
python scripts/seed_kb.py
# Re-run any time after adding teacher materials (see data/teacher_materials/README.md)
# --reset clears the existing KB first
```

First run downloads `BAAI/bge-m3` from Hugging Face. If your network blocks
Hugging Face, set `HF_ENDPOINT=https://hf-mirror.com` in the environment.

## Run

One command (API + both UIs):

```bash
python scripts/run_all.py
```

Or separately:

```bash
uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
streamlit run app/ui/student_app.py --server.port 8501
streamlit run app/ui/teacher_app.py --server.port 8502
```

- API + OpenAPI docs: http://127.0.0.1:8000/docs
- Student UI: http://127.0.0.1:8501
- Teacher UI: http://127.0.0.1:8502 (usernames must start with `teacher_`)

## Windows-specific notes

- **System proxy**: if a system proxy (e.g. Clash) is enabled, the UIs bypass
  it for localhost (`trust_env=False`); the LLM client *uses* the proxy for
  external APIs. If LLM calls fail with timeouts, check the proxy.
- CRLF line endings are harmless; git may warn about them.

## Data locations

| Path | Content |
|------|---------|
| `data/app.db` | SQLite: users, resources, profiles, logs |
| `chroma_db/` | Chroma vector index |
| `data/uploaded/` | teacher-uploaded files (local only) |
| `data/teacher_materials/` | teacher batch materials + manifest (local only) |
| `results/` | experiment raw results and reports |

Backing up `data/app.db` + `chroma_db/` + `data/uploaded/` is sufficient to
restore the whole system (everything else is reconstructable via seed).

## Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| `No LLM API key configured` | fill `.env` and restart |
| LLM request timeouts | provider blocked → check proxy / try another provider key |
| First seed is very slow | BGE-M3 model downloading; or `embedding_device` set to CPU |
| UIs show "Cannot reach the backend" | start the API first (`scripts/run_all.py` does) |
| Port already in use | change ports in run_all / commands |
