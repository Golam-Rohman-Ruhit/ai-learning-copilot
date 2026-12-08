# Evaluation Report — Experiments A, B, C

Test set: 68 questions (58 answerable across 2 disciplines × 3 levels incl. cross-language; 10 unanswerable).
Simulated profiles: 12 (teacher-labeled). Unified test conditions; raw results retained.
No accuracy target is imposed — results are reported as measured.

## Experiment A — direct LLM vs baseline RAG vs tag-filtered RAG

| Mode | n | Correct (judged) | Abstained | Recall@5 | Citation acc | Mean latency (ms) |
|------|---|------------------|-----------|----------|--------------|-------------------|
| direct | 68 | 58/58 (100.0%) | 0/58 | n/a | n/a | 2655 ± 550 |
| baseline_rag | 68 | 51/58 (87.9%) | 5/58 | 0.655 ± 0.475 | 0.207 ± 0.174 | 4689 ± 3985 |
| filtered_rag | 68 | 52/58 (89.7%) | 4/58 | 0.707 ± 0.455 | 0.228 ± 0.176 | 5832 ± 4507 |

### Experiment A — failure cases (judged INCORRECT)

- direct: none
- baseline_rag:
  - Q15: What is the Bergeron process?…
  - Q28: Which Python structure maps keys to values?…
  - Q30: Which structure gives an average O(1) membership test?…
  - Q36: Why should bar chart y-axes start at zero?…
  - Q51: How does level-adaptive prompting help differentiated learning?…
- filtered_rag:
  - Q21: Why is radar reflectivity proportional to the sixth power of particle diameter?…
  - Q28: Which Python structure maps keys to values?…
  - Q30: Which structure gives an average O(1) membership test?…
  - Q51: How does level-adaptive prompting help differentiated learning?…
  - Q66: 什么是过拟合？…

## Experiment A2 — model ablation (same filtered RAG, different LLMs)

| Model | Correctness | Abstained | Recall@5 | Citation acc | Latency (ms) |
|-------|-------------|-----------|----------|--------------|--------------|
| DeepSeek (deepseek-chat) | 52/58 (89.7%) | 4/58 | 0.707 | 0.228 | 5832 |
| NVIDIA (nemotron-3.5-lightning) | 51/58 (87.9%) | 5/58 | 0.707 | 0.228 | 21034 |

## Experiment B — discipline-only vs profile-weighted recommendation

| Profile | Discipline-only P@5 | Weighted P@5 |
|---------|---------------------|--------------|
| sim_mf1 | 0.40 | 0.40 |
| sim_mf2 | 0.60 | 0.80 |
| sim_mi1 | 0.00 | 0.60 |
| sim_mi2 | 0.00 | 0.60 |
| sim_ma1 | 0.00 | 0.60 |
| sim_ma2 | 0.00 | 0.40 |
| sim_if1 | 0.40 | 0.60 |
| sim_if2 | 0.40 | 0.40 |
| sim_ii1 | 0.00 | 0.20 |
| sim_ii2 | 0.00 | 0.60 |
| sim_ia1 | 0.00 | 0.60 |
| sim_ia2 | 0.00 | 0.60 |
| **Mean** | **0.150** | **0.533** |

## Experiment C — functional tests

See docs/evaluation/expC_cases.md (14 automated cases, all passing).

## Figures

- ![correctness](results/figures/expA_correctness.png)
- ![recall/citation](results/figures/expA_recall_citation.png)
- ![latency](results/figures/expA_latency.png)
- ![expB](results/figures/expB_paired.png)
- ![evidence](results/figures/expA_evidence.png)

## Error analysis

Failure categories are analyzed in the thesis: missing tags, retrieval misses,
and generation errors, with examples retained in the raw result files.
