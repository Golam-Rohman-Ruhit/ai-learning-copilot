# Demo Video Script (3–5 minutes)

Suggested recording: screen capture with voiceover, 1080p. Launch everything
with `python scripts/run_all.py` before recording.

## 0:00–0:20 — Title & goal
- Show the README title screen: "AI Learning Copilot — LLM-based differentiated
  AI general-education agent".
- One line: "This prototype answers questions from tagged course materials with
  citations, and recommends resources matched to each learner's profile."

## 0:20–0:50 — Knowledge base (teacher side)
- Open the Teacher UI, log in as `teacher_demo`.
- Show **All resources**: the seeded KB (30 resources, 6 case tasks, two
  disciplines × three levels) — mention the tag dictionary.
- (Optional, prepared in advance) Upload one PDF, show it entering the **Review
  queue**, approve it, and note it is now searchable.

## 0:50–1:30 — Diagnosis & profile (student side)
- Open the Student UI, log in as `student_demo`.
- Take the diagnostic quiz (pre-fill answers): show the score, the resulting
  level, and weak knowledge points.

## 1:30–2:20 — Cited Q&A (the core)
- Ask "Why does relative humidity rise when air cools?" — show the answer with
  numbered citations and the source excerpts.
- Ask a question in Chinese (e.g. "大气中大部分天气发生在哪一层？") — show the
  cross-language answer.
- Ask something outside the materials ("What is the capital of Bhutan?") — show
  the abstention message instead of a hallucinated answer.

## 2:20–3:00 — Recommendations & tasks
- Show **Recommendations** with the score breakdown (0.4P + 0.4K + 0.2D).
- Mark one resource complete; show **My tasks** and the updated weak points.

## 3:00–3:40 — Behind the scenes & evaluation
- Switch to a terminal: run `pytest -q` (120 tests, green) and show
  `results/expA_*` / `expB_*` report files (Experiments A/B), and mention the
  64-question testset, 12 simulated profiles, and the 14 functional test cases.

## 3:40–4:30 — Handover
- Show the repo: `docs/` (deployment guide, user manual, DB schema),
  `data/teacher_materials/README.md` (how to add real course materials),
  and note what is explicitly future work (4 discipline groups, hybrid
  retrieval + reranking, knowledge tracing, class analytics).
- Close: "Complete, reproducible, handover-ready — no API keys in the repo."
