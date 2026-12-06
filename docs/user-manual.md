# User Manual

The interface is English-first; knowledge-base materials keep their original language,
and the assistant answers in the language of the question (Chinese questions work).

## Student walkthrough (http://127.0.0.1:8501)

1. **Log in** with any anonymous username (e.g. `student_01`). No password, no
   real personal data — the system only stores this username.

2. **Diagnostic quiz** — choose your discipline (meteorology/geoscience or
   information engineering), load the questions, answer all of them, and submit.
   You immediately get: your score, your level (foundation / intermediate /
   advanced), and your weak knowledge points.

3. **Ask** — type a question. The assistant retrieves matching course material
   filtered by your discipline and level, answers with numbered citations, and
   shows the source excerpts. If the material is insufficient it says so instead
   of guessing ("I cannot reliably answer this question…").

4. **Recommendations** — top-5 resources ranked by
   `S = 0.4·discipline fit + 0.4·knowledge-gap fit + 0.2·difficulty fit`,
   each with its score breakdown. Click **Mark complete** when you finish one —
   your weak points update automatically.

5. **My tasks** — your completion history.

## Teacher walkthrough (http://127.0.0.1:8502)

Log in with a username starting with `teacher_` (e.g. `teacher_ann`).

1. **Upload** — pick a PDF / DOCX / PPTX / MD / TXT file, give it a title,
   select discipline, level, knowledge points (from the tag dictionary),
   resource type and source. The file is validated immediately; the resource is
   created as **pending** and is NOT yet searchable.

2. **Review queue** — every pending resource appears here with its tags.
   **Approve** → the document is chunked and indexed into the knowledge base.
   **Reject** (with a note) → it stays out of the KB. Students only ever see
   approved resources.

3. **All resources** — filter by discipline and status.

4. **Logs** — recent Q&A (question, abstained?, mode, latency) and activity
   (login, upload, review, quiz, task completion). All data is anonymous.

## Batch-adding teacher materials

For many files at once, use the local batch folder instead of the UI:
drop files + a `manifest.json` into `data/teacher_materials/` and re-run
`python scripts/seed_kb.py` — see `data/teacher_materials/README.md`.
