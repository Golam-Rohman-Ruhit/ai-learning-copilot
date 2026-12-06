# Machine Learning Basics

## The Learning Problem

Machine learning builds models that map inputs to outputs by learning from examples. Formally: given a training set of (feature vector x, label y) pairs, find a function f such that f(x) approximates y on unseen data.

## Model Families

Linear models: simple and interpretable. Linear regression fits a line (or hyperplane) minimizing squared errors. Logistic regression outputs class probabilities for classification.

Tree models: decision trees split the feature space with rules like "if humidity > 70 then...". Ensembles of trees — random forests and gradient boosting (XGBoost, LightGBM) — are strong default models for tabular data.

Nearest neighbours: k-NN classifies a point by the majority label of its k nearest training points. It needs a distance metric and performs poorly in high dimensions.

Neural networks: layers of connected units with nonlinear activations, trained by gradient descent. They dominate images, text, and audio.

## Training, Validation, Test

Split data into three parts: training set (fit the model), validation set (tune hyperparameters), test set (final unbiased estimate). Never tune on the test set; the test set is evaluated only once.

## Loss and Optimization

Training minimizes a loss function measuring prediction error: mean squared error for regression, cross-entropy for classification. Gradient descent iteratively updates parameters in the direction that reduces the loss; the learning rate controls step size.

## Overfitting and Regularization

Overfitting occurs when the model fits training noise. Remedies: more data, simpler models, regularization (penalizing large weights), early stopping, and cross-validation. Underfitting occurs when the model is too simple; remedy by increasing capacity or adding features.

## Evaluation Metrics

Classification: accuracy, precision, recall, F1, and ROC-AUC (especially for imbalanced classes). Regression: mean absolute error, root mean squared error, R-squared.

## Review Questions

- Why must the test set be used only once?
- Name two remedies for overfitting.
