# Case Task: Build a k-NN Weather Classifier

## Scenario

You have a small labelled dataset of 40 days. Each day has two features — temperature (in °C) and humidity (in %) — and a label: "rain" or "no rain". Your task is to build a k-nearest-neighbours classifier from scratch and evaluate it.

## Your Tasks

1. Write a function `euclidean_distance(a, b)` for two feature vectors.
2. Write a function `knn_predict(train_X, train_y, x, k)` that returns the majority label of the k nearest training points, with a tie-breaking rule of your choice (document it).
3. Split the data into training and test sets, predict for k = 1, 3, 5, and report accuracy for each.
4. Explain why accuracy alone might be misleading, and report precision and recall for the "rain" class at the best k.
5. Discuss one failure case you observed and its likely cause.

## Starter Code

train_X = [[25, 80], [18, 60], [30, 90], ...]  # extend to 40 points
train_y = ["rain", "no rain", "rain", ...]

## Deliverable

A Python script plus a short report (300-500 words) with the metrics table and your discussion.

## Rubric

- Correct distance and k-NN implementation (35%)
- Correct train/test split and metrics (30%)
- Insightful discussion of failure cases (25%)
- Code clarity (10%)
