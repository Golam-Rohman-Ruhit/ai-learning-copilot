# Python Basics

## Why Python

Python is a high-level, interpreted programming language known for readable syntax and a rich ecosystem for data analysis, scientific computing, and artificial intelligence. Code is organized in indentation blocks rather than braces.

## Variables and Types

Variables hold values without explicit type declarations. Core types:

- int: whole numbers, e.g. 42
- float: decimals, e.g. 3.14
- str: text, e.g. "weather"
- bool: True or False
- list: ordered, mutable collection, e.g. [1, 2, 3]
- dict: key-value mapping, e.g. {"temp": 25}

## Control Flow

Conditionals choose between branches:

if temperature > 30:
    print("hot")
elif temperature > 15:
    print("mild")
else:
    print("cold")

Loops repeat work. A for loop iterates over sequences; a while loop repeats while a condition holds. Use break to exit early and continue to skip an iteration.

## Functions

Functions bundle reusable logic with def, take parameters, and return results:

def celsius_to_fahrenheit(c):
    return c * 9 / 5 + 32

## Strings and F-Strings

F-strings interpolate values into strings: f"The temperature is {t} degrees" inserts the value of t. Useful string methods include split, strip, upper, and replace.

## Reading and Writing Files

with open("data.txt", encoding="utf-8") as f:
    content = f.read()

The with statement guarantees the file is closed afterwards, even if an error occurs.

## Review Questions

- What is the difference between a list and a dict?
- Why is `with open(...)` preferred over manually closing files?
