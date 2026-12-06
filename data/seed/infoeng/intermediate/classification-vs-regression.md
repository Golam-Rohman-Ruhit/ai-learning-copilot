# Classification versus Regression

## Two Supervised Tasks

Supervised learning splits into two main problem types. Regression predicts a continuous quantity: temperature, price, height. Classification predicts a discrete category: rain or no rain, spam or not spam, image class.

## Regression Details

Linear regression fits coefficients minimizing squared error. Extensions handle nonlinearity (polynomial features, splines) and non-Gaussian targets (Poisson regression for counts, quantile regression for risk). Evaluation uses mean absolute error (MAE), root mean squared error (RMSE), and R-squared.

## Classification Details

Binary classification distinguishes two classes; multi-class handles many; multi-label allows several labels per example. Models output scores that are converted to decisions via a threshold. Choosing the threshold trades precision against recall — pick it from the validation set according to the business cost of each error type.

## Metrics That Matter

Accuracy is misleading for imbalanced data: predicting "no rain" always gives 90% accuracy in a dry climate. Better:

Precision: of predicted positives, how many are correct.
Recall: of actual positives, how many were found.
F1: harmonic mean of precision and recall.
ROC-AUC: probability that a random positive ranks above a random negative.

## Confusion Matrix

The confusion matrix counts true positives (TP), false positives (FP), true negatives (TN), and false negatives (FN):

Precision = TP / (TP + FP)
Recall = TP / (TP + FN)

## Choosing the Framing

Many problems can be framed either way. Rainfall could be a regression (amount in mm) or classification (rain/no rain, or severity classes). The framing should match the decision the prediction supports.

## Review Questions

- When is accuracy a poor metric?
- Write the formulas for precision and recall from the confusion matrix.
