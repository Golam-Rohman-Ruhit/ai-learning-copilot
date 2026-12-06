# Ensemble Forecasting

## The Chaos Problem

The atmosphere is a chaotic system: tiny differences in the initial state grow over time and eventually dominate the forecast. This was formalized by Lorenz in the 1960s, who showed that deterministic long-range prediction is impossible in principle. Errors double roughly every two to three days of forecast range.

## The Ensemble Idea

Instead of one forecast from one initial condition, an ensemble runs many forecasts from slightly different initial states (and sometimes different models or parameterizations), producing a set of possible future scenarios. The ensemble distribution estimates forecast uncertainty.

## Perturbation Methods

Initial perturbations are not random noise: they are designed to sample the fastest-growing error directions. Singular vectors and bred vectors are computed to find the directions in which small errors grow most quickly. Modern systems also use ensembles of data assimilation (EDA) to represent analysis uncertainty.

## Ensemble Products

Ensemble mean: the average of all members, often smoother and more skilful than any single member at long ranges.
Spread: the variance across members, indicating how uncertain the forecast is.
Probability products: the fraction of members exceeding a threshold (for example, probability of precipitation above 20 mm), which directly supports risk-based decisions.
Spaghetti plots: all member trajectories overlaid, visualizing divergence over time.

## Verification of Probabilistic Forecasts

Probabilistic forecasts are verified with measures such as the Brier score (mean squared error of probabilities), rank histograms (checking that observations behave like random draws from the ensemble), and reliability diagrams (comparing forecast probability with observed frequency).

## Uses

Ensembles underpin medium-range forecasting (3-15 days), tropical cyclone track cones, seasonal prediction, and climate projections. The cone of uncertainty in hurricane forecasts is constructed from ensemble spread.

## Review Questions

- Why can a deterministic forecast never be perfectly accurate beyond a week?
- What does a rank histogram tell you about an ensemble?
