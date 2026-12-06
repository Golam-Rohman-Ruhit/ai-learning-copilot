"""Automatic metadata suggestion: discipline, level, knowledge points.

Two signals, merged: (1) nearest existing KB chunks vote with their metadata,
weighted by similarity; (2) a keyword lexicon for cold starts (empty KB).
"""
from collections import Counter

from app.kb.tags import TAG_DICT

KEYWORD_MAP = {
    "meteorology-geoscience": [
        "atmosphere", "weather", "climate", "precipitation", "forecast", "storm",
        "radar", "satellite", "wind", "pressure", "cloud", "temperature",
        "humidity", "cyclone", "meteorolog",
    ],
    "information-engineering": [
        "python", "machine learning", "neural network", "model", "algorithm",
        "data", "transformer", "attention", "training", "gradient",
        "embedding", "retrieval", "programming", "deep learning",
    ],
    "mathematics": [
        "theorem", "equation", "calculus", "derivative", "integral", "algebra",
        "matrix", "vector space", "probability", "statistics", "function",
        "proof", "geometry", "linear algebra", "differential equation",
    ],
}
ADVANCED_KEYWORDS = [
    "transformer", "attention", "ensemble", "vorticity", "data assimilation",
    "backpropagation", "bayesian", "self-attention",
]


def suggest_tags(text: str, store=None, k: int = 10) -> dict:
    """Return {"discipline", "level", "knowledge_points"} for a document's text."""
    discipline_votes: Counter = Counter()
    level_votes: Counter = Counter()
    kp_votes: Counter = Counter()

    if store is not None:
        for hit in store.search(text[:3000], k=k):
            discipline_votes[hit.metadata.get("discipline", "")] += hit.score
            level_votes[hit.metadata.get("level", "")] += hit.score
            for kp in hit.metadata.get("kps") or []:
                kp_votes[kp] += hit.score

    lowered = text.lower()
    for discipline, keywords in KEYWORD_MAP.items():
        keyword_hits = sum(1 for kw in keywords if kw in lowered)
        if keyword_hits:
            discipline_votes[discipline] += 2.0 * keyword_hits

    if not discipline_votes:
        return {"discipline": None, "level": "foundation", "knowledge_points": []}
    discipline = discipline_votes.most_common(1)[0][0]

    level = level_votes.most_common(1)[0][0] if level_votes else "foundation"
    if any(kw in lowered for kw in ADVANCED_KEYWORDS):
        level = "advanced" if level_votes.get("advanced", 0) >= level_votes.get("intermediate", 0) else level

    allowed = {kp for level_kps in TAG_DICT.get(discipline, {}).values() for kp in level_kps}
    ranked_kps = [kp for kp, _ in kp_votes.most_common() if kp in allowed]
    if not ranked_kps:
        ranked_kps = list(TAG_DICT.get(discipline, {}).get(level, []))
    return {
        "discipline": discipline,
        "level": level if level in TAG_DICT.get(discipline, {}) else "foundation",
        "knowledge_points": ranked_kps[:3],
    }
