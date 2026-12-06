# Case Task: Build a Mini RAG System over Course Notes

## Scenario

You have a folder of 10 course-note markdown files about meteorology and AI. Your task is to build a minimal retrieval-augmented generation pipeline that answers questions with citations.

## Your Tasks

1. Write a chunker that splits each file into passages of about 200 words with 50 words of overlap, keeping (filename, chunk_index) metadata.
2. Build a vector index. You may use any embedding method, including a hash-based or TF-IDF embedding — the pipeline matters more than the model.
3. Implement retrieval: given a question, return the top 3 chunks with similarity scores.
4. Implement a citation-aware prompt template that instructs an LLM to answer only from the retrieved chunks and cite them as [1], [2], [3].
5. Design an abstention rule: if the best score is below a threshold, output "I cannot reliably answer this question from the course materials."
6. Test with three questions: one clearly answerable, one answerable only in another language's notes, and one about a topic absent from the notes. Report the behaviour of all three.

## Deliverable

A runnable script plus a report (400-600 words) describing your pipeline, the three test cases, and one failure mode you observed.

## Rubric

- Correct chunking with metadata (20%)
- Working retrieval with scores (20%)
- Correct citation prompt and abstention logic (30%)
- Honest report of three test behaviours (30%)
