# Case Task: Parse a Weather Data File

## Scenario

You receive `station_data.csv` with rows like:

date,station,temperature,humidity,pressure
2026-12-01,Nanjing,18.5,62,1015
2026-12-02,Nanjing,19.0,60,1013
2026-12-03,Nanjing,,61,1012

Some temperature values are missing (empty strings).

## Your Tasks

1. Write a Python script that reads the file with the `csv` module and skips malformed rows.
2. Compute, for each station: the number of valid temperature readings, the mean temperature, and the mean pressure.
3. Handle missing temperatures by skipping them in the mean but keeping the row for pressure statistics — explain your choice.
4. Add a validation step that flags implausible temperatures (below -60 °C or above 50 °C) and prints a warning without crashing.
5. Print a small summary table (use f-strings for formatting).

## Deliverable

A Python script plus a short explanation (200-300 words) of your missing-data strategy.

## Rubric

- Correct CSV parsing with error tolerance (30%)
- Correct aggregation and missing-value handling (30%)
- Validation without crashing (20%)
- Clear explanation and formatting (20%)
