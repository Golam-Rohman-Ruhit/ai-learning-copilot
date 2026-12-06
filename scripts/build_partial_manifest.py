"""Build an open-corpus manifest for files already on disk (partial seed).

The full fetchers write the complete manifest at their end; this lets the KB
grow incrementally while downloads continue. Idempotent; merges with any
existing manifest.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.fetch_open_corpus import (  # noqa: E402
    ARXIV_PAPERS,
    FIXED_SOURCES,
    MANIFEST_PATH,
    OUT_DIR,
    STULL_CHAPTERS,
)


def main() -> None:
    entries = []

    def add(filename, title, discipline, level, kps, rtype, source):
        entries.append({
            "file": filename, "title": title, "discipline": discipline,
            "level": level, "knowledge_points": kps, "resource_type": rtype,
            "source": source, "case": False,
        })

    for tag, title, disc, level, kps, rtype, source, _url in FIXED_SOURCES:
        filename = f"{tag}.pdf"
        if (OUT_DIR / filename).exists():
            add(filename, title, disc, level, kps, rtype, source)
    for tag, title, disc, level, kps, arxiv_id in ARXIV_PAPERS:
        filename = f"{tag}.pdf"
        if (OUT_DIR / filename).exists():
            add(filename, title, disc, level, kps, "paper",
                f"arXiv:{arxiv_id} (author-approved open preprint)")
    for fragment, title, level, kps in STULL_CHAPTERS:
        filename = f"stull-{fragment.lower()}.pdf"
        if (OUT_DIR / filename).exists():
            add(filename, f"Stull, Practical Meteorology — {title}",
                "meteorology-geoscience", level, kps, "textbook",
                "Stull, Practical Meteorology (CC BY-NC-SA)")

    if MANIFEST_PATH.exists():
        existing = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        known = {(e["file"], e["title"]) for e in existing}
        entries = existing + [e for e in entries if (e["file"], e["title"]) not in known]
    MANIFEST_PATH.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifest: {len(entries)} entries -> {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
