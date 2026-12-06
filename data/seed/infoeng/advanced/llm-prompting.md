# Large Language Model Prompting

## How LLMs Generate

An LLM generates text token by token, predicting each next token from the preceding context. The prompt is the entire input context; changing it changes the distribution of continuations. Prompt engineering is the craft of steering generation through instructions and examples.

## Prompt Structure

Effective prompts state the role (you are a patient tutor), the task (explain X), the audience or level (for a beginner), the format (use numbered steps), and constraints (cite sources, answer in English, say when you do not know).

## Techniques

Zero-shot: direct instruction with no examples.
Few-shot: several input-output examples demonstrating the desired behaviour.
Chain-of-thought: instructing the model to reason step by step, which improves accuracy on multi-step problems.
Retrieval grounding: prepend retrieved passages and instruct the model to answer only from them, with numbered citations.
Output formatting: asking for structured output (JSON, bullet lists, tables) improves machine-readability.

## Level Adaptation

The same material can be presented differently per learner level. For foundation learners: define all terms, use analogies, avoid jargon. For intermediate: standard course treatment. For advanced: rigorous treatment, edge cases, connections to related concepts. These differences can be encoded as prompt templates selected by the learner's level.

## Failure Modes

Hallucination: confident fabrication, especially for specific facts outside context. Mitigate with grounding and abstention instructions.
Prompt injection: untrusted content inside the prompt instructs the model to misbehave; retrieved documents and user inputs must be treated as data, not instructions.
Over-citation: citing sources that do not support the claim. Ask the model to cite only passages actually used.

## Evaluation of Prompts

Evaluate prompts on a fixed test set with fixed sampling parameters; measure answer correctness, format compliance, and abstention behaviour. Record prompts verbatim for reproducibility.

## Review Questions

- What belongs in a well-structured prompt?
- How does level-adaptive prompting help differentiated learning?
