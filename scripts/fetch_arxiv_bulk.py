"""Bulk-fetch arXiv papers for the open corpus and append them to its manifest.

Usage: python scripts/fetch_arxiv_bulk.py [--max N]

Sources (author-approved open preprints on arXiv):
- physics.ao-ph (Atmospheric & Oceanic Physics) -> meteorology, advanced
- cs.CL search "retrieval augmented generation" -> information engineering, advanced
- cs.LG (Machine Learning) -> information engineering, advanced

Downloads are threaded (6 workers, ~1s spacing), direct-then-proxy per file,
idempotent (existing PDFs skipped), and appended to data/open_corpus/manifest.json.
"""
import argparse
import json
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402

from app.config import PROJECT_ROOT  # noqa: E402

OUT_DIR = PROJECT_ROOT / "data" / "open_corpus" / "arxiv"
MANIFEST_PATH = PROJECT_ROOT / "data" / "open_corpus" / "manifest.json"
ARXIV_API = "https://export.arxiv.org/api/query"
PDF_URL = "https://arxiv.org/pdf/{arxiv_id}"
REQUEST_SPACING_S = 1.0
WORKERS = 6

QUERIES = [
    # (label, query, discipline, knowledge_points)
    ("ao-ph", 'cat:physics.ao-ph', "meteorology-geoscience", ["numerical-prediction-basics"]),
    ("rag", 'all:"retrieval augmented generation" AND cat:cs.CL', "information-engineering", ["rag-systems"]),
    ("cs-lg", 'cat:cs.LG', "information-engineering", ["neural-networks"]),
    ("wf", 'all:"weather forecasting" AND cat:physics.ao-ph', "meteorology-geoscience", ["numerical-prediction-basics"]),
    ("clim", 'all:"climate" AND cat:physics.ao-ph', "meteorology-geoscience", ["climate-zones"]),
    ("llm", 'all:"large language model" AND cat:cs.CL', "information-engineering", ["transformers"]),
    ("dl", 'all:"deep learning" AND cat:cs.LG', "information-engineering", ["neural-networks"]),
    ("nlp", 'all:"natural language processing" AND cat:cs.CL', "information-engineering", ["transformers"]),
    ("math-na", 'cat:math.NA', "mathematics", ["numerical-methods"]),
    ("math-pr", 'all:"probability" AND cat:math.PR', "mathematics", ["probability"]),
    ("math-ca", 'all:"calculus" AND cat:math.CA', "mathematics", ["calculus"]),
]

_LOCK = threading.Lock()
_LAST_REQUEST = {"t": 0.0}


def throttled_get(url: str, params: dict, timeout: float = 60.0) -> httpx.Response:
    with _LOCK:
        wait = _LAST_REQUEST["t"] + REQUEST_SPACING_S - time.time()
        if wait > 0:
            time.sleep(wait)
        _LAST_REQUEST["t"] = time.time()
    for trust_env in (False, True):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, trust_env=trust_env) as client:
                return client.get(url, params=params)
        except httpx.HTTPError:
            continue
    raise RuntimeError(f"unreachable: {url}")


def fetch_papers(label: str, query: str, max_results: int) -> list[dict]:
    params = {"search_query": query, "start": 0, "max_results": max_results,
              "sortBy": "submittedDate", "sortOrder": "descending"}
    response = throttled_get(ARXIV_API, params, timeout=90)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(response.text)
    papers = []
    for entry in root.findall("atom:entry", ns):
        arxiv_id = entry.find("atom:id", ns).text.split("/abs/")[-1]
        title = re.sub(r"\s+", " ", entry.find("atom:title", ns).text or "").strip()
        papers.append({"arxiv_id": arxiv_id, "title": title, "label": label})
    return papers


def download_one(paper: dict) -> dict | None:
    dest = OUT_DIR / f"{paper['arxiv_id'].replace('/', '_')}.pdf"
    if dest.exists():
        return paper
    for trust_env in (False, True):
        try:
            with httpx.Client(timeout=180, follow_redirects=True, trust_env=trust_env) as client:
                response = client.get(PDF_URL.format(arxiv_id=paper["arxiv_id"]))
                if response.status_code == 200 and len(response.content) > 10000:
                    dest.write_bytes(response.content)
                    return paper
        except httpx.HTTPError:
            continue
        time.sleep(1.5)
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=70, help="papers per query")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    papers: list[dict] = []
    for label, query, discipline, kps in QUERIES:
        try:
            fetched = fetch_papers(label, query, args.max)
        except Exception as exc:  # noqa: BLE001 — one failed query must not kill the run
            print(f"QUERY FAILED {label}: {exc}")
            continue
        for paper in fetched:
            paper.update({"discipline": discipline, "knowledge_points": kps})
        papers.extend(fetched)
        print(f"{label}: {len(fetched)} papers")

    print(f"Downloading {len(papers)} PDFs with {WORKERS} workers...")
    done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(download_one, paper) for paper in papers]
        for future in as_completed(futures):
            if future.result():
                done += 1
    print(f"Downloaded/verified {done}/{len(papers)}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) \
        if MANIFEST_PATH.exists() else []
    titles = {entry["title"] for entry in manifest}
    added = 0
    for paper in papers:
        full_title = f"arXiv {paper['arxiv_id']} — {paper['title']}"
        if full_title in titles or not (OUT_DIR / f"{paper['arxiv_id'].replace('/', '_')}.pdf").exists():
            continue
        manifest.append({
            "file": f"arxiv/{paper['arxiv_id'].replace('/', '_')}.pdf",
            "title": full_title,
            "discipline": paper["discipline"],
            "level": "advanced",
            "knowledge_points": paper["knowledge_points"],
            "resource_type": "paper",
            "source": f"arXiv:{paper['arxiv_id']} (author-approved open preprint)",
            "case": False,
        })
        titles.add(full_title)
        added += 1
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifest now has {len(manifest)} entries (+{added}).")


if __name__ == "__main__":
    main()
