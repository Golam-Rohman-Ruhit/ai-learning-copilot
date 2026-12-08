"""Experiment A: direct LLM vs baseline RAG vs filtered RAG on a fixed testset.

Usage:
    python scripts/eval_qa.py --mode direct
    python scripts/eval_qa.py --mode baseline_rag
    python scripts/eval_qa.py --mode filtered_rag
    python scripts/eval_qa.py --mode filtered_rag --limit 5

Requires a configured LLM key (.env) and a seeded knowledge base. Raw results and
failure cases are retained under results/expA_<mode>.json plus a report.
"""
import argparse
import os
import json
import sys
import time
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session  # noqa: E402

from app.config import PROJECT_ROOT, Settings  # noqa: E402
from app.db.models import Resource  # noqa: E402
from app.db.session import build_engine, init_db  # noqa: E402
from app.kb.vector_store import VectorStore  # noqa: E402
from app.llm.client import generate_chat  # noqa: E402
from app.llm.prompts import ABSTAIN_MESSAGE  # noqa: E402
from app.rag.generator import answer_question  # noqa: E402
from scripts.metrics import citation_accuracy, mean_latency, recall_at_k  # noqa: E402

TESTSET_PATH = PROJECT_ROOT / "data" / "eval" / "qa_testset.json"
RESULTS_DIR = PROJECT_ROOT / "results"

JUDGE_SYSTEM = (
    "You grade answers. Compare the student answer with the gold answer. "
    "The student answer is CORRECT if its core facts match the gold answer. "
    "Output a single word: CORRECT or INCORRECT."
)

DIRECT_PROMPT = (
    "Answer the question directly using your own knowledge. "
    "Answer in the same language as the question.\n\nQuestion: {question}"
)


def load_testset() -> list[dict]:
    return json.loads(TESTSET_PATH.read_text(encoding="utf-8"))


def judge(llm, question: str, gold_answer: str, student_answer: str) -> str:
    """LLM-as-judge: CORRECT / INCORRECT / ERROR."""
    messages = [
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": (
            f"Question: {question}\nGold answer: {gold_answer}\n"
            f"Student answer: {student_answer}"
        )},
    ]
    try:
        verdict = llm(messages).strip().upper()
        return verdict if verdict in ("CORRECT", "INCORRECT") else "ERROR"
    except Exception:  # noqa: BLE001 — judge failure must not kill the run
        return "ERROR"


def run_direct(settings, llm, testset: list[dict]) -> list[dict]:
    rows = []
    for item in testset:
        start = time.perf_counter()
        try:
            answer = llm([
                {"role": "user", "content": DIRECT_PROMPT.format(question=item["question"])}
            ])
            latency_ms = (time.perf_counter() - start) * 1000
            rows.append({
                "id": item["id"], "mode": "direct", "abstained": False,
                "answer": answer, "citations": [], "evidence_score": None,
                "latency_ms": latency_ms, "judged": (
                    judge(llm, item["question"], item["gold_answer"], answer)
                    if item["answerable"] else "n/a"
                ),
                "answerable": item["answerable"],
                "gold_resources": item["gold_resources"],
            })
        except Exception as exc:  # noqa: BLE001
            rows.append({
                "id": item["id"], "mode": "direct", "abstained": False,
                "answer": f"ERROR: {exc}", "citations": [], "evidence_score": None,
                "latency_ms": (time.perf_counter() - start) * 1000,
                "judged": "ERROR", "answerable": item["answerable"],
                "gold_resources": item["gold_resources"],
            })
    return rows


def run_rag(settings, llm, store, title_to_id, testset: list[dict], mode: str) -> list[dict]:
    rows = []
    for item in testset:
        try:
            result = answer_question(
                store, llm, item["question"], item["discipline"], item["level"], mode=mode,
                settings=settings,
            )
        except Exception as exc:  # noqa: BLE001 — retain failures, keep the run alive
            rows.append({
                "id": item["id"], "mode": mode, "abstained": False,
                "answer": f"ERROR: {exc}", "citations": [], "evidence_score": None,
                "latency_ms": None, "judged": "ERROR", "answerable": item["answerable"],
                "gold_resources": item["gold_resources"], "recall_at_5": None,
                "citation_accuracy": None,
            })
            continue
        cited_ids = [c.resource_id for c in result.citations]
        rows.append({
            "id": item["id"], "mode": mode, "abstained": result.abstained,
            "answer": result.text,
            "citations": [{"resource_id": c.resource_id, "title": c.title} for c in result.citations],
            "evidence_score": result.evidence_score,
            "latency_ms": result.latency_ms,
            "judged": (
                judge(llm, item["question"], item["gold_answer"], result.text)
                if item["answerable"] and not result.abstained else
                ("abstained" if result.abstained else "n/a")
            ),
            "answerable": item["answerable"],
            "gold_resources": item["gold_resources"],
            "recall_at_5": (
                recall_at_k(cited_ids, [title_to_id[t] for t in item["gold_resources"]], k=5)
                if item["answerable"] else None
            ),
            "citation_accuracy": (
                citation_accuracy(
                    [{"resource_id": c.resource_id} for c in result.citations],
                    {title_to_id[t] for t in item["gold_resources"]},
                )
                if item["answerable"] and result.citations else None
            ),
        })
        if len(rows) % 10 == 0:
            partial = RESULTS_DIR / f"expA_{mode}.partial.json"
            partial.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return rows


def effective_abstained(row: dict) -> bool:
    """True when the gate abstained OR the model's answer is refusal wording."""
    if row.get("abstained"):
        return True
    answer = (row.get("answer") or "").strip()
    return answer.startswith(ABSTAIN_MESSAGE.splitlines()[0][:60])


def summarize(rows: list[dict], mode: str) -> str:
    rows = [{**r, "abstained": effective_abstained(r)} for r in rows]
    answerable = [r for r in rows if r["answerable"]]
    judged = [r for r in answerable if r["judged"] in ("CORRECT", "INCORRECT")]
    correct = sum(1 for r in judged if r["judged"] == "CORRECT")
    abstained = sum(1 for r in answerable if r["abstained"])
    recalled = [r["recall_at_5"] for r in answerable if r.get("recall_at_5") is not None]
    cited = [r["citation_accuracy"] for r in answerable if r.get("citation_accuracy") is not None]
    latencies = [r["latency_ms"] for r in rows if not r["abstained"]]
    unanswerable_ok = sum(
        1 for r in rows if not r["answerable"] and r["abstained"]
    )
    lines = [
        f"# Experiment A report — mode: {mode}",
        f"- Questions: {len(rows)} (answerable: {len(answerable)}, unanswerable: {len(rows) - len(answerable)})",
        f"- Correctness (judged): {correct}/{len(judged)} "
        f"({correct / len(judged):.1%})" if judged else "- Correctness: no judged rows",
        f"- Abstained on answerable questions: {abstained}/{len(answerable)}",
        f"- Recall@5: mean {sum(recalled) / len(recalled):.3f} over {len(recalled)} labeled questions"
        if recalled else "- Recall@5: n/a",
        f"- Citation accuracy: mean {sum(cited) / len(cited):.3f} over {len(cited)} cited answers"
        if cited else "- Citation accuracy: n/a",
        f"- Mean latency (non-abstained): {mean_latency(latencies):.0f} ms",
        f"- Unanswerable questions correctly abstained: {unanswerable_ok}/{len(rows) - len(answerable)}",
        "",
        "No accuracy target is imposed; raw results and failure cases are retained below.",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment A for one mode")
    parser.add_argument("--mode", required=True, choices=["direct", "baseline_rag", "filtered_rag"])
    parser.add_argument("--provider", default="", help="force a single LLM provider (model ablation)")
    parser.add_argument("--label", default="", help="output-file label for ablated runs")
    parser.add_argument("--limit", type=int, default=0, help="limit questions (debug)")
    args = parser.parse_args()

    if args.provider:
        os.environ["LLM_PROVIDER"] = args.provider
        os.environ["LLM_FALLBACK_PROVIDERS"] = "[]"  # exact single-model comparison
    settings = Settings()
    if not settings.has_llm_key:
        sys.exit("No LLM API key configured — set keys in .env first")
    llm = partial(generate_chat, settings=settings)
    testset = load_testset()
    if args.limit:
        testset = testset[: args.limit]

    engine = build_engine(settings)
    init_db(engine)
    rows = []
    if args.mode == "direct":
        rows = run_direct(settings, llm, testset)
    else:
        store = VectorStore(settings)
        with Session(engine) as db:
            title_to_id = {r.title: r.id for r in db.query(Resource).all()}
        rows = run_rag(
            settings, llm, store, title_to_id, testset,
            mode="baseline" if args.mode == "baseline_rag" else "filtered",
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = f"{args.mode}_{args.label}" if args.label else args.mode
    out = RESULTS_DIR / f"expA_{slug}.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    report = RESULTS_DIR / f"expA_{slug}.md"
    report.write_text(summarize(rows, slug), encoding="utf-8")
    print(f"Wrote {out} and {report}")


if __name__ == "__main__":
    main()
