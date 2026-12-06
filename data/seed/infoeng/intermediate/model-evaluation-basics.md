# Model Evaluation Basics

## Why Evaluation Is Hard

A model that scores well on its training data may be useless in practice. Evaluation exists to estimate performance on unseen data, compare models fairly, and detect overfitting before deployment.

## Holdout Evaluation

Split the data once into training and test. Simple, but the estimate varies with the split. For small datasets use stratified splits so class proportions are preserved.

## Cross-Validation

k-fold cross-validation splits data into k folds, trains k times, each time holding out one fold for evaluation, and averages the results. It uses data more efficiently and gives a variance estimate. Nested cross-validation keeps hyperparameter tuning honest by separating tuning folds from evaluation folds.

## Beyond a Single Number

Report a metric with its uncertainty (mean and standard deviation across folds). Compare models with paired tests where possible, and always compare against a simple baseline (majority class, historical average) — a model that cannot beat a trivial baseline has no value.

## Error Analysis

Aggregate metrics hide where models fail. Inspect the worst errors: are they concentrated in a class, a data source, or a value range? Error analysis often reveals data problems (mislabeled examples) rather than model problems. A confusion matrix per class shows which classes are confused with which.

## Reproducibility

Fix random seeds, record data versions, and version the code. An evaluation that cannot be rerun with the same results cannot be trusted. Save predictions and raw outputs alongside summaries so later questions can be answered without rerunning experiments.

## Review Questions

- What is the advantage of k-fold cross-validation over a single holdout?
- Why should every evaluation include a trivial baseline?
