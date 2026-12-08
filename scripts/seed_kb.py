"""Seed the knowledge base from data/seed and data/teacher_materials manifests.

Usage: python scripts/seed_kb.py [--reset]
"""
import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT, Settings  # noqa: E402
from app.db.models import Resource  # noqa: E402
from app.db.session import build_engine, init_db  # noqa: E402
from app.ingestion.chunker import chunk_with_pages  # noqa: E402
from app.ingestion.parsers import parse_document_with_pages  # noqa: E402
from app.kb.tags import validate_tags  # noqa: E402
from app.kb.vector_store import VectorStore  # noqa: E402

SEED_DIR = PROJECT_ROOT / "data" / "seed"
TEACHER_DIR = PROJECT_ROOT / "data" / "teacher_materials"
OPEN_CORPUS_DIR = PROJECT_ROOT / "data" / "open_corpus"


@dataclass
class SeedReport:
    n_resources: int = 0
    n_cases: int = 0
    n_chunks: int = 0
    n_skipped: int = 0
    per_discipline_level: Counter = field(default_factory=Counter)


def _project_relative_path(path: Path) -> str:
    """Store paths the download endpoint can resolve: relative to PROJECT_ROOT."""
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def open_corpus_dir() -> Path:
    """Corpus location — CORPUS_DIR env can point at any large drive."""
    configured = Settings().corpus_dir
    return Path(configured) if configured else OPEN_CORPUS_DIR


def load_manifests() -> list[dict]:
    """Merge manifest entries from the seed corpus and teacher materials."""
    entries: list[dict] = []
    for directory in (SEED_DIR, TEACHER_DIR, open_corpus_dir()):
        manifest = directory / "manifest.json"
        if not manifest.exists():
            continue
        for entry in json.loads(manifest.read_text(encoding="utf-8")):
            entries.append({**entry, "_path": str(directory / entry["file"])})
    return entries


def seed_entries(db: Session, store, entries: list[dict], existing_titles: set[str],
                 report: SeedReport) -> SeedReport:
    """Index manifest entries not already present. Idempotent; shared by the
    CLI seed and the teacher batch-import endpoint."""
    for entry in entries:
        if entry["title"] in existing_titles:
            continue
        ok, errors, warnings = validate_tags(
            entry["discipline"], entry["level"], entry["knowledge_points"]
        )
        if not ok:
            print(f"[seed] SKIP {entry['title']}: {errors}")
            report.n_skipped += 1
            continue
        for warning in warnings:
            print(f"[seed] WARN {entry['title']}: {warning}")
        file_path = Path(entry["_path"])
        if not file_path.exists():
            print(f"[seed] SKIP {entry['title']}: file missing ({entry['file']})")
            report.n_skipped += 1
            continue
        text = parse_document_with_pages(file_path)
        chunk_pages = chunk_with_pages(text)
        chunks = [chunk for chunk, _page in chunk_pages]
        pages = [page for _chunk, page in chunk_pages]
        resource = Resource(
            title=entry["title"],
            discipline=entry["discipline"],
            level=entry["level"],
            knowledge_points=entry["knowledge_points"],
            resource_type=entry.get("resource_type", "document"),
            source=entry.get("source", ""),
            file_path=_project_relative_path(file_path),
            status="approved",
            chunk_count=len(chunks),
            uploaded_by="seed",
        )
        db.add(resource)
        db.flush()
        store.add_chunks(
            resource.id,
            resource.title,
            resource.discipline,
            resource.level,
            resource.knowledge_points,
            "approved",
            chunks,
            pages=pages,
        )
        report.n_resources += 1
        report.n_chunks += len(chunks)
        if entry.get("case"):
            report.n_cases += 1
        report.per_discipline_level[(entry["discipline"], entry["level"])] += 1
        existing_titles.add(entry["title"])
    return report


def seed_kb(settings: Settings | None = None, reset: bool = False, embedding_fn=None) -> SeedReport:
    """Index all manifest entries not already seeded. Idempotent."""
    settings = settings or Settings()
    engine = build_engine(settings)
    init_db(engine)
    store = VectorStore(settings, embedding_fn=embedding_fn)
    report = SeedReport()
    with Session(engine) as db:
        if reset:
            for resource in db.execute(select(Resource)).scalars().all():
                store.delete_resource(resource.id)
                db.delete(resource)
            db.commit()
        existing_titles = {r.title for r in db.execute(select(Resource)).scalars().all()}
        seed_entries(db, store, load_manifests(), existing_titles, report)
        db.commit()
    engine.dispose()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the course knowledge base")
    parser.add_argument("--reset", action="store_true", help="clear existing KB first")
    args = parser.parse_args()
    report = seed_kb(Settings(), reset=args.reset)
    print(f"Seeded {report.n_resources} resources ({report.n_cases} case tasks), "
          f"{report.n_chunks} chunks, skipped {report.n_skipped}")


if __name__ == "__main__":
    main()
