# Advanced Model Evaluation

## Beyond Held-Out Accuracy

Production systems need evaluation beyond a single accuracy number: distribution shifts, calibration, fairness, and robustness all matter. This unit covers evaluation techniques used in real ML engineering.

## Distribution Shift

Models are trained on one distribution and deployed on another. Covariate shift: the input distribution changes (new sensor, new region). Label shift: class proportions change. Concept drift: the relationship itself changes over time. Detect shift by monitoring input statistics and model confidence; retrain or adapt when drift is material.

## Calibration

A model is calibrated if its confidence matches its accuracy: 80% of predictions made at 80% confidence are correct. Modern neural networks are often overconfident. Calibration measures: expected calibration error (ECE), reliability diagrams. Temperature scaling — dividing logits by a temperature tuned on validation data — is a simple effective fix.

## Error Taxonomy

Systematic error analysis classifies failures: dataset errors (wrong labels), representation gaps (classes or dialects missing from training), model limitations (systematic confusion of similar classes), and deployment mismatches (preprocessing differences). Each class has a different remedy; misclassifying an error's cause wastes effort.

## Offline versus Online Evaluation

Offline evaluation uses held-out data: cheap, repeatable, but blind to real-world distribution. Online evaluation (A/B tests, canary deployments) measures live behaviour: slower, riskier, and the final authority. Use both: offline gates for regressions, online for launch decisions.

## Evaluation of RAG and Generative Systems

Generative systems add dimensions: answer correctness (judged by humans or LLM judges against a rubric), citation accuracy (does each citation support its claim), abstention behaviour (does it refuse when it should), and latency (mean and tail). Human-rated test sets of 60-100 questions with labelled evidence chunks support recall@k and citation checks.

## Reporting Standards

Report: the exact test set, the exact prompts and parameters, the model versions, the raw outputs, and the failure cases — not just summary scores. "Unified test conditions, raw results retained" is the reproducibility baseline for credible experiments.

## Review Questions

- What is calibration, and how is it measured?
- Why are offline and online evaluation both needed?
