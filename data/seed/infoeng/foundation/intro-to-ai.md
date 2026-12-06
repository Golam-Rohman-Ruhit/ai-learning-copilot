# Introduction to Artificial Intelligence

## What Is AI?

Artificial intelligence is the field of building systems that perform tasks normally requiring human intelligence: understanding language, recognizing images, making decisions, and learning from experience. Modern AI is dominated by machine learning, where systems learn patterns from data instead of following hand-written rules.

## Types of Learning

Supervised learning learns from labeled examples: given input-output pairs, the model learns to map inputs to outputs. Examples: classifying emails as spam or not, predicting tomorrow's temperature from today's observations.

Unsupervised learning finds structure in unlabeled data: clustering similar items, reducing dimensions, or discovering topics in documents.

Reinforcement learning learns by interacting with an environment and receiving rewards, such as training an agent to play a game.

## A Simple Example

A supervised learning workflow:

1. Collect labeled data (features X and labels y).
2. Split into training and test sets.
3. Choose a model (for example, a decision tree or neural network).
4. Train the model on the training set.
5. Evaluate on the test set, which the model never saw.

## Key Concepts

Features are the input variables. Labels are the target outputs. Generalization is the ability to perform well on unseen data. Overfitting happens when a model memorizes training data and generalizes poorly; it is the central pitfall in machine learning.

## Large Language Models

Large language models (LLMs) are neural networks trained on vast text corpora to predict the next token. They power chatbots, code assistants, translation, and question answering. A key limitation is hallucination: confident statements that are not grounded in facts, which is why systems like retrieval-augmented generation anchor answers to documents.

## Review Questions

- What is the difference between supervised and unsupervised learning?
- What is overfitting, and why is it a problem?
