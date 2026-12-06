"""Experiment B: discipline-only vs profile-weighted recommendation.

Usage: python scripts/eval_recommendation.py

Runs the 12 simulated profiles (data/eval/profiles.json) with teacher relevance
labels against the approved knowledge base, comparing Precision@5 for the
discipline-only baseline (S = P) and the weighted ranking (S = 0.4P + 0.4K + 0.2D).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session  # noqa: E402

from app.config import PROJECT_ROOT, Settings  # noqa: E402
from app.db import crud  # noqa: E402
from app.db.models import LearnerProfile  # noqa: E402
from app.db.session import build_engine, init_db  # noqa: E402
from app.profile.recommender import recommend  # noqa: E402
from scripts.metrics import precision_at_k  # noqa: E402

PROFILES_PATH = PROJECT_ROOT / "data" / "eval" / "profiles.json"
RESULTS_DIR = PROJECT_ROOT / "results"


def load_profiles() -> list[dict]:
    return json.loads(PROFILES_PATH.read_text(encoding="utf-8"))


def run(settings: Settings) -> list[dict]:
    engine = build_engine(settings)
    init_db(engine)
    rows: list[dict] = []
    with Session(engine) as db:
        resources = crud.list_resources(db, status="approved")
        title_to_id = {r.title: r.id for r in resources}
        id_to_title = {r.id: r.title for r in resources}
        for entry in load_profiles():
            profile = LearnerProfile(
                username=entry["name"],
                discipline=entry["discipline"],
                level=entry["level"],
                weak_points=entry["weak_points"],
                goals=entry.get("goals", []),
            )
            gold = {
                title_to_id[t] for t in entry["relevant_titles"] if t in title_to_id
            }
            for baseline in ("discipline_only", "weighted"):
                weights = (
                    {"P": 1.0, "K": 0.0, "D": 0.0}
                    if baseline == "discipline_only" else None
                )
                scored = recommend(profile, resources, n=5, weights=weights)
                pred_ids = [s.resource.id for s in scored]
                rows.append({
                    "profile": entry["name"],
                    "discipline": entry["discipline"],
                    "level": entry["level"],
                    "baseline": baseline,
                    "precision_at_5": precision_at_k(pred_ids, gold, k=5),
                    "top5": [id_to_title.get(i, "?") for i in pred_ids],
                    "relevant": sorted(id_to_title.get(i, "?") for i in gold),
                })
    return rows


def summarize(rows: list[dict]) -> str:
    lines = ["# Experiment B report — recommendation",
             "",
             "12 simulated learner profiles (not real students), teacher-labeled relevance.",
             ""]
    for baseline in ("discipline_only", "weighted"):
        subset = [r for r in rows if r["baseline"] == baseline]
        p5 = [r["precision_at_5"] for r in subset]
        lines.append(
            f"## {baseline} — mean Precision@5: {sum(p5) / len(p5):.3f}"
        )
        for row in subset:
            lines.append(
                f"- {row['profile']} ({row['discipline']}/{row['level']}): "
                f"P@5 = {row['precision_at_5']:.2f} | top5: {row['top5']}"
            )
        lines.append("")
    lines.append("Initial weights S = 0.4P + 0.4K + 0.2D are teacher-review values, "
                 "not validated optimal parameters.")
    return "\n".join(lines)


def main() -> None:
    settings = Settings()
    rows = run(settings)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "expB_recommendation.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    report = RESULTS_DIR / "expB_recommendation.md"
    report.write_text(summarize(rows), encoding="utf-8")
    print(f"Wrote {out} and {report}")


if __name__ == "__main__":
    main()
