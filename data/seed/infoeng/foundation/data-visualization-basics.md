# Data Visualization Basics

## Why Visualize

Visualization reveals patterns that numbers hide: trends over time, outliers, distributions, and relationships between variables. A well-chosen chart is often the fastest way to communicate findings.

## Chart Types

A line chart shows change over time, such as daily temperature. Time goes on the x-axis, the measured value on the y-axis.

A bar chart compares categories, such as rainfall per month or counts per group.

A histogram shows the distribution of a single numeric variable by binning values into intervals.

A scatter plot shows the relationship between two numeric variables; a visible pattern suggests correlation.

A heatmap displays a matrix of values as colours, useful for correlation matrices or spatial fields.

## Principles

Label axes with units. Start y-axes at zero for bar charts (otherwise differences are visually exaggerated). Choose colours that are distinguishable, and avoid relying on colour alone to carry meaning. Add a title that states the finding rather than just the topic.

## Matplotlib Basics

import matplotlib.pyplot as plt

temperatures = [15, 17, 19, 18, 21]
days = ["Mon", "Tue", "Wed", "Thu", "Fri"]

plt.plot(days, temperatures, marker="o")
plt.xlabel("Day")
plt.ylabel("Temperature (°C)")
plt.title("Daily temperature trend")
plt.show()

## Common Pitfalls

Pie charts with many slices are hard to read. Overplotted points hide density; consider transparency or a 2D histogram. A chart without units or axis labels is meaningless to others.

## Review Questions

- Which chart type suits a distribution of one variable?
- Why should bar chart y-axes start at zero?
