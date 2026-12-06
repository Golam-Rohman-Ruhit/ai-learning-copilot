# Data Structures in Python

## Why Data Structures Matter

The choice of data structure determines how efficiently a program can insert, search, and delete data. Choosing the right structure is one of the most practical algorithmic skills.

## Lists and Tuples

A list is an ordered, mutable sequence. It supports indexing (items[0]), slicing (items[1:3]), appending, and removing. Lists are the default general-purpose sequence.

A tuple is an immutable sequence, often used for records where positions have meaning, such as coordinates (lat, lon). Immutability makes tuples safe to share.

## Dictionaries

A dict maps unique keys to values with average O(1) lookup. It is the natural structure for labeled data:

station = {"name": "Nanjing", "temperature": 18.2, "pressure": 1015}

Common operations: station["temperature"], station.get("humidity", default), and iterating with .items().

## Sets

A set stores unique elements with fast membership tests (x in s). Sets are ideal for deduplication and set algebra: union, intersection, difference.

## Stacks and Queues

A stack is last-in-first-out; Python lists work directly with append and pop. A queue is first-in-first-out; use collections.deque for efficient pops from the front.

## Choosing a Structure

- Need order and mutation? list.
- Need key lookup? dict.
- Need uniqueness or set operations? set.
- Need fixed records? tuple.

## Complexity Intuition

List membership and index searches are O(n) in the worst case; dict and set lookups are O(1) on average. For large data, this difference can be the difference between seconds and hours.

## Review Questions

- When would you choose a set over a list?
- What does average O(1) lookup mean for a dict?
