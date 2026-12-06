# LLM Fine-Tuning: Core Concepts

## Pretraining versus Fine-Tuning

Pretraining trains the model on vast text to predict the next token, learning general language and knowledge. Fine-tuning continues training on a smaller, task-specific dataset to specialize behaviour: instruction following, domain style, or format compliance.

## When Fine-Tuning Helps

Fine-tuning is most valuable for: consistent output format, domain terminology and style, tasks where the desired behaviour is hard to describe in a prompt, and efficiency (a small fine-tuned model may replace a large prompted one). It is unnecessary — and often harmful — when retrieval grounding or prompting already achieves the behaviour.

## Parameter-Efficient Fine-Tuning (PEFT)

Full fine-tuning updates all weights, requiring heavy hardware. LoRA (Low-Rank Adaptation) freezes the base model and trains small low-rank matrices injected into attention layers, cutting memory and compute by orders of magnitude while matching full fine-tuning on many tasks.

## The Training Recipe

1. Collect and clean instruction data (instruction, input, output triples).
2. Format with the model's chat template.
3. Train with a low learning rate for 1-3 epochs, monitoring validation loss.
4. Evaluate on held-out tasks; compare against the base model and prompting baselines.

## Risks

Catastrophic forgetting: the model loses general abilities when fine-tuned too aggressively. Data contamination: evaluation examples leaking into training inflate scores. Overfitting: small datasets memorized. Mitigate with data deduplication, small learning rates, and early stopping.

## Fine-Tuning versus RAG

They solve different problems: RAG supplies external knowledge without changing weights (updatable, auditable, citeable); fine-tuning changes behaviour itself (style, format, skills) but knowledge becomes stale and harder to audit. Many production systems combine both.

## Review Questions

- When is fine-tuning preferable to prompting alone?
- How does LoRA reduce training cost?
