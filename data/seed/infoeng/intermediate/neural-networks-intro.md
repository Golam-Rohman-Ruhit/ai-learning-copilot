# Neural Networks: An Introduction

## From Neurons to Networks

A neural network is a composition of simple units. Each unit computes a weighted sum of its inputs, adds a bias, and applies a nonlinear activation function. Stacking many units in layers lets the network approximate complex functions.

## Layers

Input layer: the raw features.
Hidden layers: intermediate representations. Depth (many hidden layers) is what makes networks "deep".
Output layer: predictions — a single unit for regression, one unit per class with softmax for multi-class classification.

## Activation Functions

ReLU (rectified linear unit): f(x) = max(0, x), the default for hidden layers because it trains efficiently.
Sigmoid: squashes to (0,1), used for binary outputs.
Softmax: normalizes a vector of scores into probabilities summing to one.

## Training: Backpropagation

Training proceeds in two passes. Forward pass: compute predictions and the loss. Backward pass (backpropagation): compute gradients of the loss with respect to every parameter using the chain rule. An optimizer (SGD, Adam) then updates parameters. This repeats over the training data in batches; one pass over all data is an epoch.

## Practical Considerations

Data normalization helps training stability. Batch size trades gradient noise against speed. Learning rate is the most important hyperparameter: too high diverges, too low trains slowly. Overfitting is controlled with dropout (randomly disabling units), weight decay, and early stopping.

## A Minimal Training Loop (PyTorch)

for epoch in range(epochs):
    for x_batch, y_batch in loader:
        predictions = model(x_batch)
        loss = loss_fn(predictions, y_batch)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

## Review Questions

- What role does the activation function play?
- Explain the forward and backward passes in one sentence each.
