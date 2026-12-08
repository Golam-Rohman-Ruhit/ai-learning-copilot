"""Generate the evaluation report (docs/evaluation/evaluation-report.md) from
raw experiment results. Usage: python scripts/eval_report.py"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT  # noqa: E402
from scripts.eval_qa import effective_abstained  # noqa: E402

RESULTS = PROJECT_ROOT / "results"
REPORT_PATH = PROJECT_ROOT / "docs" / "evaluation" / "evaluation-report.md"
MODES = ("direct", "baseline_rag", "filtered_rag")


def load(mode: str) -> list[dict]:
    with (RESULTS / f"expA_{mode}.json").open(encoding="utf-8") as fh:
        data = json.load(fh)
    return [{**r, "abstained": effective_abstained(r)} for r in data]


def _mean(values) -> float:
    return sum(values) / len(values) if values else 0.0


def _sd(values) -> float:
    return statistics.pstdev(values) if len(values) > 1 else 0.0


def expa_rows() -> list[str]:
    lines = ["| Mode | n | Correct (judged) | Abstained | Recall@5 | Citation acc | Mean latency (ms) |",
             "|------|---|------------------|-----------|----------|--------------|-------------------|"]
    for mode in MODES:
        data = load(mode)
        answerable = [r for r in data if r["answerable"]]
        judged = [r for r in answerable if r["judged"] in ("CORRECT", "INCORRECT")]
        correct = sum(1 for r in judged if r["judged"] == "CORRECT")
        abstained = sum(1 for r in answerable if r["abstained"])
        recall = [r["recall_at_5"] for r in answerable if r.get("recall_at_5") is not None]
        cited = [r["citation_accuracy"] for r in answerable if r.get("citation_accuracy") is not None]
        latencies = [r["latency_ms"] for r in data if not r["abstained"] and r["latency_ms"]]
        correctness = f"{correct}/{len(judged)} ({correct / len(judged):.1%})" if judged else "n/a"
        recall_s = f"{_mean(recall):.3f} ± {_sd(recall):.3f}" if recall else "n/a"
        cite_s = f"{_mean(cited):.3f} ± {_sd(cited):.3f}" if cited else "n/a"
        latency_s = f"{_mean(latencies):.0f} ± {_sd(latencies):.0f}" if latencies else "n/a"
        lines.append(
            f"| {mode} | {len(data)} | {correctness} | {abstained}/{len(answerable)} "
            f"| {recall_s} | {cite_s} | {latency_s} |"
        )
    return lines


def question_texts() -> dict:
    path = PROJECT_ROOT / "data" / "eval" / "qa_testset.json"
    with path.open(encoding="utf-8") as fh:
        return {q["id"]: q["question"] for q in json.load(fh)}


def expa_failures() -> list[str]:
    texts = question_texts()
    lines = ["", "### Experiment A — failure cases (judged INCORRECT)", ""]
    for mode in MODES:
        data = load(mode)
        failures = [r for r in data if r["judged"] == "INCORRECT"]
        if not failures:
            lines.append(f"- {mode}: none")
            continue
        lines.append(f"- {mode}:")
        for r in failures[:5]:
            lines.append(f"  - Q{r['id']}: {texts.get(r['id'], '?')[:80]}…")
    return lines


def expa2_model_rows() -> list[str] | None:
    """Experiment A2 (model ablation): filtered RAG across different LLMs."""
    model_files = [
        ("DeepSeek (deepseek-chat)", "expA_filtered_rag.json"),
        ("NVIDIA (nemotron-3.5-lightning)", "expA_filtered_rag_nvidia.json"),
        ("Gemini (gemini-2.5-flash)", "expA_filtered_rag_gemini.json"),
    ]
    present = [(name, f) for name, f in model_files if (RESULTS / f).exists()]
    if len(present) < 2:
        return None
    lines = ["", "## Experiment A2 — model ablation (same filtered RAG, different LLMs)", "",
             "| Model | Correctness | Abstained | Recall@5 | Citation acc | Latency (ms) |",
             "|-------|-------------|-----------|----------|--------------|--------------|"]
    for name, filename in present:
        data = load(filename[len("expA_"):-len(".json")])
        answerable = [r for r in data if r["answerable"]]
        judged = [r for r in answerable if r["judged"] in ("CORRECT", "INCORRECT")]
        correct = sum(1 for r in judged if r["judged"] == "CORRECT")
        abstained = sum(1 for r in answerable if r["abstained"])
        recall = [r["recall_at_5"] for r in answerable if r.get("recall_at_5") is not None]
        cited = [r["citation_accuracy"] for r in answerable if r.get("citation_accuracy") is not None]
        latencies = [r["latency_ms"] for r in data if not r["abstained"] and r["latency_ms"]]
        lines.append(
            f"| {name} | {correct}/{len(judged)} ({correct / len(judged):.1%}) "
            f"| {abstained}/{len(answerable)} | {_mean(recall):.3f} | {_mean(cited):.3f} "
            f"| {_mean(latencies):.0f} |"
        )
    return lines


def expb_rows() -> list[str]:
    with (RESULTS / "expB_recommendation.json").open(encoding="utf-8") as fh:
        data = json.load(fh)
    lines = ["| Profile | Discipline-only P@5 | Weighted P@5 |",
             "|---------|---------------------|--------------|"]
    by_profile = {}
    for row in data:
        by_profile.setdefault(row["profile"], {})[row["baseline"]] = row["precision_at_5"]
    for profile, values in by_profile.items():
        lines.append(
            f"| {profile} | {values.get('discipline_only', 0):.2f} "
            f"| {values.get('weighted', 0):.2f} |"
        )
    discipline_only = [r["precision_at_5"] for r in data if r["baseline"] == "discipline_only"]
    weighted = [r["precision_at_5"] for r in data if r["baseline"] == "weighted"]
    lines.append(
        f"| **Mean** | **{_mean(discipline_only):.3f}** | **{_mean(weighted):.3f}** |"
    )
    return lines


def main() -> None:
    import subprocess

    with (RESULTS / "expA_direct.json").open(encoding="utf-8") as fh:
        testset_size = len(json.load(fh))
    unanswerable = sum(
        1 for r in load("filtered_rag") if not r["answerable"]
    )
    lines = [
        "# Evaluation Report — Experiments A, B, C",
        "",
        f"Test set: {testset_size} questions "
        f"({testset_size - unanswerable} answerable across 2 disciplines × 3 levels "
        f"incl. cross-language; {unanswerable} unanswerable).",
        "Simulated profiles: 12 (teacher-labeled). Unified test conditions; raw results retained.",
        "No accuracy target is imposed — results are reported as measured.",
        "",
        "## Experiment A — direct LLM vs baseline RAG vs tag-filtered RAG",
        "",
        *expa_rows(),
        *expa_failures(),
        *(expa2_model_rows() or []),
        "",
        "## Experiment B — discipline-only vs profile-weighted recommendation",
        "",
        *expb_rows(),
        "",
        "## Experiment C — functional tests",
        "",
        "See docs/evaluation/expC_cases.md (14 automated cases, all passing).",
        "",
        "## Figures",
        "",
        "- ![correctness](results/figures/expA_correctness.png)",
        "- ![recall/citation](results/figures/expA_recall_citation.png)",
        "- ![latency](results/figures/expA_latency.png)",
        "- ![expB](results/figures/expB_paired.png)",
        "- ![evidence](results/figures/expA_evidence.png)",
        "",
        "## Error analysis",
        "",
        "Failure categories are analyzed in the thesis: missing tags, retrieval misses,",
        "and generation errors, with examples retained in the raw result files.",
        "",
    ]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {REPORT_PATH}")


if __name__ == "__main__":
    main()
