# Transformers and Attention

## The Problem with Recurrence

Early sequence models processed text word by word (RNNs, LSTMs), which made long-range dependencies hard to learn and training slow because steps cannot be parallelized. The Transformer (Vaswani et al., 2017) replaced recurrence with attention.

## Self-Attention

Attention lets each token look directly at every other token and weight their relevance. For each token, three vectors are computed: query (what am I looking for), key (what do I contain), value (the content itself). Attention weights come from query-key similarity (scaled dot product), and the output is a weighted sum of values.

Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) V

The division by sqrt(d_k) keeps gradients stable. Multi-head attention runs several attention heads in parallel, letting the model attend to different relationships (syntax, references, topics) simultaneously.

## The Transformer Architecture

Encoder: stacks of self-attention plus feed-forward layers, with residual connections and layer normalization. Encoders build contextual representations of the input.
Decoder: masked self-attention (each position sees only previous positions) plus cross-attention over the encoder output. Decoders generate text token by token.

Modern families: encoder-only models (BERT) for understanding tasks; decoder-only models (GPT, LLaMA, Qwen) for generation; encoder-decoder (T5) for translation-style tasks.

## Positional Encoding

Attention is order-agnostic by itself, so positional information is added — either fixed sinusoidal encodings or learned position embeddings.

## Why Scale Matters

Scaling laws show that loss improves predictably with model size, data, and compute. This empirical regularity drove the LLM era: the same architecture, scaled up, develops emergent capabilities such as few-shot learning and reasoning.

## Review Questions

- What do query, key, and value represent in attention?
- Why does a decoder use masked self-attention?
