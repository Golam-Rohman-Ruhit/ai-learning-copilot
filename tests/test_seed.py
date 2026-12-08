"""Tests for the knowledge-base seed script."""
import pytest
from pathlib import Path
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import Resource
from app.db.session import build_engine
from scripts.seed_kb import seed_kb
from tests.fakes import FakeEmbeddings


@pytest.fixture
def seeded(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    # Isolate from the heavy open-corpus manifests — seeding tests cover the
    # sample corpus only (open-corpus merging is covered by
    # test_load_manifests_includes_open_corpus).
    monkeypatch.setattr("scripts.seed_kb.OPEN_CORPUS_DIR", tmp_path / "no_open_corpus")
    monkeypatch.setattr("scripts.seed_kb.TEACHER_DIR", tmp_path / "no_teacher")
    settings = Settings()
    report = seed_kb(settings, embedding_fn=FakeEmbeddings())
    return tmp_path, settings, report


def _resource_count(settings) -> int:
    engine = build_engine(settings)
    with Session(engine) as db:
        return db.execute(select(func.count()).select_from(Resource)).scalar_one()


def test_seed_counts(seeded):
    tmp_path, settings, report = seeded
    assert report.n_resources >= 30
    assert report.n_cases >= 6
    assert report.n_skipped == 0
    for discipline in ("meteorology-geoscience", "information-engineering"):
        for level in ("foundation", "intermediate", "advanced"):
            assert report.per_discipline_level[(discipline, level)] >= 4
    assert _resource_count(settings) == report.n_resources


def test_seed_idempotent(seeded):
    tmp_path, settings, report = seeded
    report2 = seed_kb(settings, embedding_fn=FakeEmbeddings())
    assert report2.n_resources == 0
    assert _resource_count(settings) == report.n_resources


def test_all_seeded_resources_approved(seeded):
    tmp_path, settings, report = seeded
    engine = build_engine(settings)
    with Session(engine) as db:
        statuses = set(db.execute(select(Resource.status)).scalars().all())
        assert statuses == {"approved"}


def test_load_manifests_includes_open_corpus(tmp_path, monkeypatch):
    """Open-corpus manifests (downloaded books/papers) merge at seed time."""
    import json

    open_dir = tmp_path / "open_corpus"
    open_dir.mkdir()
    entry = {
        "file": "book.pdf", "title": "Open Book", "discipline": "meteorology-geoscience",
        "level": "foundation", "knowledge_points": ["atmosphere-basics"],
        "resource_type": "textbook", "source": "open", "case": False,
    }
    (open_dir / "manifest.json").write_text(json.dumps([entry]), encoding="utf-8")
    monkeypatch.setattr("scripts.seed_kb.OPEN_CORPUS_DIR", open_dir)

    from scripts.seed_kb import load_manifests

    entries = load_manifests()
    assert any(e["title"] == "Open Book" and "_path" in e for e in entries)


def test_seed_skips_missing_files(tmp_path, monkeypatch):
    """Corpus files may live in R2 only — missing files skip cleanly."""
    import json

    open_dir = tmp_path / "open_corpus"
    open_dir.mkdir()
    (open_dir / "manifest.json").write_text(json.dumps([
        {"file": "gone.pdf", "title": "Missing Book", "discipline": "meteorology-geoscience",
         "level": "foundation", "knowledge_points": ["atmosphere-basics"],
         "resource_type": "textbook", "source": "x", "case": False},
    ]), encoding="utf-8")
    monkeypatch.setattr("scripts.seed_kb.OPEN_CORPUS_DIR", open_dir)
    monkeypatch.setattr("scripts.seed_kb.TEACHER_DIR", tmp_path / "no_teacher")
    monkeypatch.setattr("scripts.seed_kb.SEED_DIR", tmp_path / "no_seed")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    from app.config import Settings
    from scripts.seed_kb import seed_kb
    from tests.fakes import FakeEmbeddings

    report = seed_kb(Settings(_env_file=None), embedding_fn=FakeEmbeddings())
    assert report.n_skipped == 1
    assert report.n_resources == 0  # missing files add nothing


def test_seeded_file_path_resolves_from_project_root(seeded):
    """Download endpoints resolve PROJECT_ROOT/file_path — seed must store that."""
    tmp_path, settings, report = seeded
    from sqlalchemy.orm import Session

    from app.config import PROJECT_ROOT
    from app.db.models import Resource
    from app.db.session import build_engine
    from sqlalchemy import select

    engine = build_engine(settings)
    with Session(engine) as db:
        resource = db.execute(select(Resource).limit(1)).scalar_one()
    stored = Path(resource.file_path)
    resolved = stored if stored.is_absolute() else PROJECT_ROOT / stored
    assert resolved.exists(), f"{resolved} must exist for the download endpoint"


def test_seed_reset_clears_then_reseeds(seeded):
    tmp_path, settings, report = seeded
    report2 = seed_kb(settings, reset=True, embedding_fn=FakeEmbeddings())
    assert report2.n_resources == report.n_resources
    assert _resource_count(settings) == report.n_resources
