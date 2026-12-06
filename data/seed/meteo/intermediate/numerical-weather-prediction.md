# Numerical Weather Prediction: The Basics

## From Observations to Grids

Numerical weather prediction (NWP) solves the physical equations governing the atmosphere on a three-dimensional grid. Modern global models have horizontal grid spacings of about 10 to 25 km, with dozens of vertical levels.

## The Primitive Equations

The core equations describe conservation of momentum (the equations of motion), conservation of mass (the continuity equation), conservation of energy (the thermodynamic equation), the ideal gas law, and conservation of water substance. These partial differential equations are discretized and integrated forward in time.

## Data Assimilation

Forecasts begin with an analysis: an estimate of the current state combining a short-range forecast (the background) with observations. Techniques such as 4D-Var and ensemble Kalman filters weigh the background and observations by their estimated errors. Without good assimilation, even a perfect model produces poor forecasts.

## Parameterization

Processes smaller than the grid, such as cumulus convection, turbulence, and cloud microphysics, cannot be resolved and must be parameterized. Parameterizations are the largest source of uncertainty in models.

## Ensembles

Because the atmosphere is chaotic, small initial errors grow and eventually dominate a forecast. Ensemble prediction runs the model many times with slightly perturbed initial conditions and physics, producing a distribution of outcomes. The spread of the ensemble indicates forecast uncertainty; at about 10-14 days the spread is so large that the forecast has little skill.

## Skill and Verification

Forecasts are verified against observations using metrics such as anomaly correlation and root-mean-square error. Skill has steadily improved: today's 5-day forecasts are as accurate as 3-day forecasts were a generation ago.

## Review Questions

- Why is data assimilation necessary for NWP?
- What does ensemble spread tell a forecaster?
