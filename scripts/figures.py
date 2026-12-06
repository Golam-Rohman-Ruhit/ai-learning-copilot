"""Research-report figures for Experiments A and B.

Usage: python scripts/figures.py   (after running the eval scripts)
Produces results/figures/*.png (300 dpi) and *.svg.

Design: dataviz-method compliant — validated categorical palette (slots 1-3
blue/orange/aqua pass all-pairs CVD gates on light), thin marks, direct value
labels (relief rule for orange/aqua on light), single axes, recessive grid.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT  # noqa: E402

RESULTS = PROJECT_ROOT / "results"
FIGURES = RESULTS / "figures"

SERIES = {"direct": "#257de0", "baseline_rag": "#f47230", "filtered_rag": "#00b894"}
PAIR = {"discipline_only": "#257de0", "weighted": "#f47230"}
INK = "#191919"
SECONDARY = "#666666"
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "text.color": INK,
    "axes.edgecolor": BASELINE,
    "axes.labelcolor": SECONDARY,
    "xtick.color": SECONDARY,
    "ytick.color": SECONDARY,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "axes.axisbelow": True,
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
    "figure.dpi": 150,
})


def load_expa(mode: str) -> list[dict]:
    with (RESULTS / f"expA_{mode}.json").open(encoding="utf-8") as fh:
        return json.load(fh)


def load_expb() -> list[dict]:
    with (RESULTS / "expB_recommendation.json").open(encoding="utf-8") as fh:
        return json.load(fh)


def _style_axes(ax) -> None:
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(length=0)


def _bar_labels(ax, bars, fmt="{:.1%}") -> None:
    for bar in bars:
        ax.annotate(
            fmt.format(bar.get_height()), (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center", va="bottom", fontsize=9, color=INK,
        )


def _save(fig, name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIGURES / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)
    print(f"figure: {name}")


def fig_correctness() -> None:
    """Figure 1: judged answer correctness per mode (Experiment A)."""
    rows = {}
    for mode in SERIES:
        data = load_expa(mode)
        judged = [r for r in data if r["answerable"] and r["judged"] in ("CORRECT", "INCORRECT")]
        correct = sum(1 for r in judged if r["judged"] == "CORRECT")
        rows[mode] = correct / len(judged) if judged else 0.0
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(list(rows), list(rows.values()), width=0.55,
                  color=[SERIES[m] for m in rows])
    _bar_labels(ax, bars)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Answer correctness (judged)")
    ax.set_title("Experiment A — answer correctness by mode", loc="left", color=INK, weight="bold")
    _style_axes(ax)
    _save(fig, "expA_correctness")


def fig_recall_citation() -> None:
    """Figure 2: Recall@5 and citation accuracy for the two RAG modes."""
    metrics = {}
    for mode in ("baseline_rag", "filtered_rag"):
        data = load_expa(mode)
        recall = [r["recall_at_5"] for r in data if r["recall_at_5"] is not None]
        cited = [r["citation_accuracy"] for r in data if r["citation_accuracy"] is not None]
        metrics[mode] = {
            "recall": sum(recall) / len(recall) if recall else 0.0,
            "citation": sum(cited) / len(cited) if cited else 0.0,
        }
    fig, ax = plt.subplots(figsize=(6, 4))
    x = [0, 1]
    width = 0.32
    recall_bars = ax.bar([i - width / 2 for i in x], [metrics[m]["recall"] for m in metrics],
                         width, color="#257de0", label="Recall@5")
    cite_bars = ax.bar([i + width / 2 for i in x], [metrics[m]["citation"] for m in metrics],
                       width, color="#f47230", label="Citation accuracy")
    _bar_labels(ax, recall_bars)
    _bar_labels(ax, cite_bars)
    ax.set_xticks(x)
    ax.set_xticklabels(["baseline RAG", "tag-filtered RAG"])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score")
    ax.set_title("Experiment A — retrieval and citation quality", loc="left", color=INK, weight="bold")
    ax.legend(frameon=False, ncols=2, loc="lower left")
    _style_axes(ax)
    _save(fig, "expA_recall_citation")


def fig_latency() -> None:
    """Figure 3: mean end-to-end latency per mode (non-abstained answers)."""
    rows = {}
    for mode in SERIES:
        data = load_expa(mode)
        latencies = [r["latency_ms"] for r in data if not r["abstained"] and r["latency_ms"]]
        rows[mode] = sum(latencies) / len(latencies) if latencies else 0.0
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(list(rows), list(rows.values()), width=0.55,
                  color=[SERIES[m] for m in rows])
    _bar_labels(ax, bars, fmt="{:.0f} ms")
    ax.set_ylabel("Mean latency (ms)")
    ax.set_title("Experiment A — mean response time by mode", loc="left", color=INK, weight="bold")
    _style_axes(ax)
    _save(fig, "expA_latency")


def fig_expb_paired() -> None:
    """Figure 4: Precision@5, discipline-only vs weighted, per simulated profile."""
    data = load_expb()
    profiles = sorted({r["profile"] for r in data})
    by_profile = {p: {} for p in profiles}
    for row in data:
        by_profile[row["profile"]][row["baseline"]] = row["precision_at_5"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = list(range(len(profiles)))
    for baseline, color in PAIR.items():
        values = [by_profile[p].get(baseline, 0.0) for p in profiles]
        ax.plot(x, values, marker="o", markersize=6, linewidth=1.5, color=color,
                label=baseline.replace("_", " "), zorder=3)
    for i, p in enumerate(profiles):
        ax.plot([i, i], [by_profile[p]["discipline_only"], by_profile[p]["weighted"]],
                color=GRID, linewidth=1, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels(profiles, rotation=45, ha="right", fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Precision@5")
    ax.set_title("Experiment B — discipline-only vs profile-weighted ranking",
                 loc="left", color=INK, weight="bold")
    ax.legend(frameon=False, loc="lower left", ncols=2)
    _style_axes(ax)
    _save(fig, "expB_paired")


def fig_evidence() -> None:
    """Figure 5: evidence-score distributions, answered vs abstained (filtered mode)."""
    data = load_expa("filtered_rag")
    answered = [r["evidence_score"] for r in data if not r["abstained"] and r["evidence_score"] is not None]
    abstained = [r["evidence_score"] for r in data if r["abstained"] and r["evidence_score"] is not None]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist([answered, abstained], bins=20, range=(0, 1), color=["#257de0", "#f47230"],
            label=["answered", "abstained"], alpha=0.85)
    ax.set_xlabel("Evidence score (mean top-3 similarity)")
    ax.set_ylabel("Questions")
    ax.set_title("Experiment A — evidence gate behaviour (tag-filtered RAG)",
                 loc="left", color=INK, weight="bold")
    ax.legend(frameon=False)
    _style_axes(ax)
    _save(fig, "expA_evidence")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig_correctness()
    fig_recall_citation()
    fig_latency()
    fig_expb_paired()
    fig_evidence()
    print("All figures written to", FIGURES)


if __name__ == "__main__":
    main()
