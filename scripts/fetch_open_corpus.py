"""Download the open-license corpus (books + classic papers) and write its manifest.

Usage: python scripts/fetch_open_corpus.py

Sources (all legally redistributable open materials):
- Stull, "Practical Meteorology" (CC BY-NC-SA) — chapter PDFs from the author's UBC page
- "Dive into Deep Learning" (CC BY 4.0) — official PDF
- "Mathematics for Machine Learning" (CC BY-NC 4.0) — official PDF
- "Understanding Deep Learning" (CC BY-NC-ND 4.0) — official PDF
- Classic arXiv papers (arXiv hosts author-approved open preprints)

PDFs are stored locally under data/open_corpus/ (gitignored); manifest.json is
committed so the KB is reproducible. Skipped/failed downloads are reported and
do not appear in the manifest.
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx

from app.config import PROJECT_ROOT  # noqa: E402

OUT_DIR = PROJECT_ROOT / "data" / "open_corpus"
MANIFEST_PATH = OUT_DIR / "manifest.json"
STULL_INDEX = "https://www.eoas.ubc.ca/books/Practical_Meteorology/"
ARXIV_PDF = "https://arxiv.org/pdf/{arxiv_id}"

# (tag, title, discipline, level, knowledge_points, resource_type, source, url)
FIXED_SOURCES = [
    ("d2l", "Dive into Deep Learning (full text)", "information-engineering",
     "intermediate", ["machine-learning-basics", "neural-networks"], "textbook",
     "Zhang, Lipton, Li, Smola — d2l.ai (CC BY 4.0)", "https://d2l.ai/d2l-en.pdf"),
    ("mml", "Mathematics for Machine Learning (full text)", "information-engineering",
     "intermediate", ["machine-learning-basics", "neural-networks"], "textbook",
     "Deisenroth, Faisal, Ong — mml-book.github.io (CC BY-NC 4.0)",
     "https://mml-book.github.io/book/mml-book.pdf"),
    ("udl", "Understanding Deep Learning (full text)", "information-engineering",
     "advanced", ["neural-networks", "transformers"], "textbook",
     "Simon J.D. Prince — udlbook.github.io (CC BY-NC-ND 4.0)",
     "https://udlbook.github.io/udlbook/UDL.pdf"),
    ("islr", "An Introduction to Statistical Learning (full text)", "information-engineering",
     "intermediate", ["machine-learning-basics"], "textbook",
     "James, Witten, Hastie, Tibshirani — statlearning.com (free official PDF)",
     "https://www.statlearning.com/s/ISLR-Seventh-Printing.pdf"),
    ("esl", "The Elements of Statistical Learning (full text)", "information-engineering",
     "advanced", ["machine-learning-basics", "model-evaluation"], "textbook",
     "Hastie, Tibshirani, Friedman — hastie.su.domains (free official PDF)",
     "https://hastie.su.domains/Papers/ESLII.pdf"),
    ("slp3", "Speech and Language Processing, 3rd ed. draft (full text)",
     "information-engineering", "advanced", ["transformers", "rag-systems"], "textbook",
     "Jurafsky & Martin — web.stanford.edu (free author-provided draft)",
     "https://web.stanford.edu/~jurafsky/slp3/ed3book_jan72025.pdf"),
    ("fpp3", "Forecasting: Principles and Practice, 3rd ed. (full text)",
     "meteorology-geoscience", "intermediate", ["numerical-prediction-basics"], "textbook",
     "Hyndman & Athanasopoulos — otexts.com/fpp3 (free official PDF)",
     "https://otexts.com/fpp3/fpp3.pdf"),
    ("osx-calc1", "OpenStax: Calculus Volume 1 (full text)", "mathematics",
     "intermediate", ["calculus"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume1-OP.pdf"),
    ("osx-calc2", "OpenStax: Calculus Volume 2 (full text)", "mathematics",
     "intermediate", ["calculus"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume2-OP.pdf"),
    ("osx-calc3", "OpenStax: Calculus Volume 3 (full text)", "mathematics",
     "intermediate", ["calculus", "linear-algebra"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume3-OP.pdf"),
    ("osx-algebra", "OpenStax: College Algebra (full text)", "mathematics",
     "foundation", ["algebra-basics"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/CollegeAlgebra-OP.pdf"),
    ("osx-stats", "OpenStax: Introductory Statistics (full text)", "mathematics",
     "foundation", ["statistics-basics", "probability"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/IntroductoryStatistics-OP.pdf"),
    ("osx-precalc", "OpenStax: Precalculus (full text)", "mathematics",
     "foundation", ["precalculus"], "textbook",
     "OpenStax (CC BY 4.0) — openstax.org",
     "https://assets.openstax.org/oscms-prodcms/media/documents/Precalculus-OP.pdf"),
]

ARXIV_PAPERS = [
    ("attention", "Attention Is All You Need", "information-engineering", "advanced",
     ["transformers"], "1706.03762"),
    ("bert", "BERT: Pre-training of Deep Bidirectional Transformers", "information-engineering",
     "advanced", ["transformers"], "1810.04805"),
    ("gpt3", "Language Models are Few-Shot Learners", "information-engineering",
     "advanced", ["transformers"], "2005.14165"),
    ("rag", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
     "information-engineering", "advanced", ["rag-systems"], "2005.11401"),
    ("vit", "An Image is Worth 16x16 Words", "information-engineering",
     "advanced", ["transformers"], "2010.11929"),
    ("resnet", "Deep Residual Learning for Image Recognition", "information-engineering",
     "intermediate", ["neural-networks"], "1512.03385"),
    ("adam", "Adam: A Method for Stochastic Optimization", "information-engineering",
     "intermediate", ["neural-networks"], "1412.6980"),
    ("dropout", "Dropout: A Simple Way to Prevent Neural Networks from Overfitting",
     "information-engineering", "intermediate", ["neural-networks"], "1207.0580"),
    ("scaling", "Scaling Laws for Neural Language Models", "information-engineering",
     "advanced", ["transformers"], "2001.08361"),
    ("cot", "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models",
     "information-engineering", "advanced", ["rag-systems"], "2201.11903"),
    ("fourcastnet", "FourCastNet: A Global Data-driven Weather Model", "meteorology-geoscience",
     "advanced", ["numerical-prediction-basics"], "2202.11214"),
    ("graphcast", "GraphCast: Learning Skillful Medium-range Weather Forecasting",
     "meteorology-geoscience", "advanced", ["numerical-prediction-basics"], "2212.12794"),
    ("pangu", "Pangu-Weather: A 3D Model for Fast and Accurate Global Weather Forecast",
     "meteorology-geoscience", "advanced", ["numerical-prediction-basics"], "2211.02556"),
    ("dgmr", "Skilful Precipitation Nowcasting using Deep Generative Models of Radar",
     "meteorology-geoscience", "advanced", ["radar-satellite-analysis"], "2104.00954"),
    ("metnet", "MetNet: A Neural Weather Model for Precipitation Forecasting",
     "meteorology-geoscience", "advanced", ["radar-satellite-analysis"], "2003.12140"),
    ("weatherbench", "WeatherBench: A Benchmark Dataset for Data-Driven Weather Forecasting",
     "meteorology-geoscience", "advanced", ["numerical-prediction-basics"], "2002.00469"),
]

# Stull chapter URL fragments → (tag, title, level, kps). Matched by regex at runtime.
STULL_CHAPTERS = [
    ("Ch01", "Atmosphere Basics", "foundation", ["atmosphere-basics"]),
    ("Ch02", "Solar and Infrared Radiation", "intermediate", ["atmospheric-physics"]),
    ("Ch03", "Thermodynamics", "intermediate", ["atmospheric-physics"]),
    ("Ch04", "Water Vapour", "foundation", ["weather-observation"]),
    ("Ch05", "Atmospheric Stability", "intermediate", ["synoptic-patterns"]),
    ("Ch06", "Clouds", "intermediate", ["atmospheric-physics"]),
    ("Ch07", "Precipitation", "intermediate", ["atmospheric-physics"]),
    ("Ch09", "Weather Reports and Maps", "foundation", ["weather-observation"]),
    ("Ch10", "Atmospheric Forces and Winds", "foundation", ["atmosphere-basics"]),
    ("Ch11", "General Circulation", "intermediate", ["synoptic-patterns"]),
    ("Ch12", "Fronts and Airmasses", "intermediate", ["synoptic-patterns"]),
    ("Ch13", "Extratropical Cyclones", "intermediate", ["synoptic-patterns"]),
    ("Ch14", "Thunderstorm Fundamentals", "advanced", ["radar-satellite-analysis"]),
    ("Ch16", "Tropical Cyclones", "advanced", ["ensemble-forecasting"]),
    ("Ch19", "Climate Zones", "foundation", ["climate-zones"]),
    ("Ch20", "Numerical Weather Prediction (NWP)", "intermediate", ["numerical-prediction-basics"]),
    ("Ch21", "Ensemble Forecasting", "advanced", ["ensemble-forecasting"]),
    ("Ch22", "Radar and Satellites", "advanced", ["radar-satellite-analysis"]),
]


def fetch(url: str, dest: Path) -> bool:
    """Download with direct-first, proxy-fallback transport. Returns success."""
    for trust_env in (False, True):
        try:
            with httpx.Client(timeout=180, follow_redirects=True, trust_env=trust_env) as client:
                response = client.get(url)
                if response.status_code == 200 and len(response.content) > 10000:
                    from app.storage_budget import budget_bytes, storage_message

                    used = sum(
                        f.stat().st_size for f in OUT_DIR.rglob("*") if f.is_file()
                    )
                    if used + len(response.content) > budget_bytes():
                        print(storage_message(used))
                        print("HARD BUDGET BREAKER: download refused — 9.5 GB limit.")
                        return False
                    dest.write_bytes(response.content)
                    return True
                print(f"  [{trust_env}] status {response.status_code} for {url}")
        except httpx.HTTPError as exc:
            print(f"  [{trust_env}] {type(exc).__name__}: {str(exc)[:70]}")
    return False


def stull_links() -> dict[str, str]:
    """Map 'ChXX' fragment → chapter PDF URL from the book index page."""
    try:
        with httpx.Client(timeout=60, follow_redirects=True, trust_env=False) as client:
            html = client.get(STULL_INDEX).text
    except httpx.HTTPError as exc:
        print(f"Stull index unreachable: {exc}")
        return {}
    links = {}
    for match in re.finditer(r'href="([^"]*(Ch\d{2})[^"]*\.pdf)"', html):
        fragment, url = match.group(2), match.group(1)
        links.setdefault(fragment, url if url.startswith("http") else STULL_INDEX + url)
    return links


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []
    failed: list[str] = []

    def add_entry(tag, title, discipline, level, kps, rtype, source, filename):
        manifest.append({
            "file": filename, "title": title, "discipline": discipline,
            "level": level, "knowledge_points": kps, "resource_type": rtype,
            "source": source, "case": False,
        })
        print(f"OK   {tag}: {title}")

    for tag, title, disc, level, kps, rtype, source, url in FIXED_SOURCES:
        dest = OUT_DIR / f"{tag}.pdf"
        if dest.exists():
            add_entry(tag, title, disc, level, kps, rtype, source, dest.name)
            continue
        print(f"FETCH {tag}: {url}")
        if fetch(url, dest):
            add_entry(tag, title, disc, level, kps, rtype, source, dest.name)
        else:
            failed.append(title)

    for tag, title, disc, level, kps, arxiv_id in ARXIV_PAPERS:
        dest = OUT_DIR / f"{tag}.pdf"
        if dest.exists():
            add_entry(tag, title, disc, level, kps, "paper",
                      f"arXiv:{arxiv_id} (author-approved open preprint)", dest.name)
            continue
        print(f"FETCH {tag}: arXiv {arxiv_id}")
        if fetch(ARXIV_PDF.format(arxiv_id=arxiv_id), dest):
            add_entry(tag, title, disc, level, kps, "paper",
                      f"arXiv:{arxiv_id} (author-approved open preprint)", dest.name)
        else:
            failed.append(title)

    links = stull_links()
    if links:
        for fragment, title, level, kps in STULL_CHAPTERS:
            url = links.get(fragment)
            if not url:
                failed.append(f"Stull {title} (link not found)")
                continue
            tag = f"stull-{fragment.lower()}"
            dest = OUT_DIR / f"{tag}.pdf"
            if dest.exists():
                add_entry(tag, f"Stull, Practical Meteorology — {title}", "meteorology-geoscience",
                          level, kps, "textbook",
                          "Stull, Practical Meteorology (CC BY-NC-SA)", dest.name)
                continue
            print(f"FETCH {tag}: {url}")
            if fetch(url, dest):
                add_entry(tag, f"Stull, Practical Meteorology — {title}", "meteorology-geoscience",
                          level, kps, "textbook",
                          "Stull, Practical Meteorology (CC BY-NC-SA)", dest.name)
            else:
                failed.append(f"Stull {title}")
    else:
        failed.append("Stull index (all chapters)")

    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nManifest: {len(manifest)} entries written to {MANIFEST_PATH}")
    if failed:
        print(f"Failed ({len(failed)}):")
        for item in failed:
            print(f"  - {item}")
    else:
        print("All sources fetched.")


if __name__ == "__main__":
    main()
