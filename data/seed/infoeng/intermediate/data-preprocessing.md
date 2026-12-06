# Data Preprocessing

## Garbage In, Garbage Out

Model quality is bounded by data quality. Preprocessing transforms raw data into a form models can learn from, and typically takes the largest share of a machine learning project's time.

## Cleaning

Handle missing values explicitly: drop the feature or row when loss is affordable, or impute with the mean, median, or a learned model. Remove duplicates. Detect outliers by domain rules or statistics (z-scores, IQR) and decide whether they are errors or valuable extremes.

## Encoding Categorical Variables

Models need numbers. Two main encodings:

One-hot encoding creates a binary column per category — safe for low-cardinality features but explodes with many categories.
Label encoding maps categories to integers — compact but implies a false order, so it suits tree models better than linear ones.

## Scaling

Distance- and gradient-based models are sensitive to feature scale:

Standardization: subtract the mean, divide by the standard deviation, giving zero mean and unit variance.
Min-max scaling: map to [0,1].
Fit scalers on the training set only, then apply to validation and test — otherwise the test data leaks into training.

## Train-Test Splits and Leakage

Data leakage occurs when information from the test set or future data influences training. Examples: scaling before splitting, imputing with full-dataset statistics, or using a feature that would not be available at prediction time (such as the label of a neighbouring future record). Leakage inflates evaluation scores and produces models that fail in production.

## Text Preprocessing

For text: normalize case, strip markup, tokenize into words or subwords, and handle language-specific issues. For retrieval systems, keep metadata (source, page) attached to each chunk so answers can be traced.

## Review Questions

- Why must scalers be fit on training data only?
- Give an example of data leakage.
