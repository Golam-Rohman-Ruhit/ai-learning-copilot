"""Prompt templates for the adaptive RAG assistant."""

DIRECT_PROMPT = (
    "Answer the question directly using your own knowledge. "
    "Answer in the same language as the question.\n\nQuestion: {question}"
)

ABSTAIN_MESSAGE = (
    "I cannot reliably answer this question based on the available course materials. "
    "Please try rephrasing it, or ask your teacher about this topic."
    "\n\n基于现有课程资料，我无法可靠地回答这个问题。请尝试换一种问法，或向老师咨询。"
)

_LEVEL_INSTRUCTIONS = {
    "foundation": (
        "You are a patient tutor for a FOUNDATION-level learner. Explain in simple language "
        "with everyday analogies, and define terms using the provided context."
    ),
    "intermediate": (
        "You are a course tutor for an INTERMEDIATE learner. Use standard course terminology "
        "and explain concepts at a normal undergraduate level."
    ),
    "advanced": (
        "You are an expert tutor for an ADVANCED learner. Be rigorous, connect the answer to "
        "related concepts, and note edge cases and limitations."
    ),
}


def _rules(abstain_message: str) -> str:
    return (
        "Rules:\n"
        "- Base your answer ONLY on the provided context chunks. Do not use outside "
        "knowledge for facts.\n"
        "- Cite every claim with the chunk number in brackets, e.g. [1] or [2][3].\n"
        "- Answer in the same language as the question.\n"
        f'- Only if none of the chunks contains information about the question, respond '
        f'with exactly this message: "{abstain_message}"'
    )


def build_qa_prompt(question: str, level: str, context_blocks: list[str]) -> list[dict]:
    """Build system + user messages for level-adapted, citation-grounded Q&A."""
    level_instruction = _LEVEL_INSTRUCTIONS.get(level, _LEVEL_INSTRUCTIONS["intermediate"])
    system = f"{level_instruction}\n\n{_rules(ABSTAIN_MESSAGE)}"
    numbered = "\n\n".join(f"[{i}] {block}" for i, block in enumerate(context_blocks, start=1))
    user = f"Question: {question}\n\nContext:\n{numbered}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
