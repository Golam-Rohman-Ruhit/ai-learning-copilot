# Python Data Processing Basics

## Processing Text Data

Real-world data is rarely clean. Text processing typically involves reading files, splitting lines, stripping whitespace, and parsing fields:

for line in open("stations.txt", encoding="utf-8"):
    parts = line.strip().split(",")
    name, temperature = parts[0], float(parts[1])

## Working with CSV Files

Python's csv module handles delimited files robustly, including quoted fields:

import csv

with open("data.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        print(row["date"], row["temperature"])

## Aggregating Data

Counting and grouping are the core of data summarization. A dict accumulates by key:

counts = {}
for item in items:
    counts[item] = counts.get(item, 0) + 1

## List Comprehensions

List comprehensions express transformations concisely:

values = [float(x) for x in parts if x != ""]

## Handling Missing Values

Missing data must be handled explicitly. Common strategies: skip the record, fill with a default, or record that the value was missing. Silently treating missing values as zero corrupts analysis.

## Sanity Checks

Validate assumptions before analysis: check field counts, value ranges, and types. A small validation function that raises a clear error when input is malformed saves hours of debugging:

def parse_temperature(text):
    value = float(text)
    if not -90 <= value <= 60:
        raise ValueError(f"implausible temperature: {value}")
    return value

## Review Questions

- Why is `csv.DictReader` preferred over naive split(",")?
- What are three strategies for handling missing values?
