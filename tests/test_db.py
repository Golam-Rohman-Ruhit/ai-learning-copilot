"""Tests for the database layer: models, session factory, CRUD."""
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import crud
from app.db.models import (
    ActivityLog,
    Base,
    LearnerProfile,
    QALog,
    QuizQuestion,
    Resource,
    TaskRecord,
    User,
)


@pytest.fixture
def engine(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    with Session(engine) as session:
        yield session


def test_user_roundtrip(db):
    user = crud.create_user(db, "student1", role="student")
    db.commit()
    fetched = db.execute(select(User).where(User.username == "student1")).scalar_one()
    assert fetched.id == user.id
    assert fetched.role == "student"
    assert fetched.created_at is not None


def test_user_username_unique(db):
    crud.create_user(db, "dup")
    db.commit()
    with pytest.raises(IntegrityError):
        crud.create_user(db, "dup")
        db.commit()
    db.rollback()


def test_get_or_create_user_returns_existing(db):
    first = crud.get_or_create_user(db, "alice")
    db.commit()
    second = crud.get_or_create_user(db, "alice")
    assert first.id == second.id
    count = db.execute(select(func.count()).select_from(User)).scalar_one()
    assert count == 1


def test_resource_roundtrip(db):
    res = Resource(
        title="Intro to Atmosphere",
        discipline="meteorology-geoscience",
        level="foundation",
        knowledge_points=["atmosphere-basics"],
        resource_type="textbook",
        source="Stull, Practical Meteorology (CC BY-NC-SA)",
        file_path="data/seed/stull_ch1.pdf",
        uploaded_by="teacher1",
    )
    db.add(res)
    db.commit()
    fetched = db.execute(
        select(Resource).where(Resource.title == "Intro to Atmosphere")
    ).scalar_one()
    assert fetched.discipline == "meteorology-geoscience"
    assert fetched.level == "foundation"
    assert fetched.knowledge_points == ["atmosphere-basics"]
    assert fetched.status == "pending"
    assert fetched.reviewed_at is None


def test_quiz_question_roundtrip(db):
    q = QuizQuestion(
        text="What is the troposphere?",
        options=["A layer of the atmosphere", "A type of cloud", "A measurement unit", "A satellite"],
        correct_index=0,
        knowledge_point="atmosphere-basics",
        discipline="meteorology-geoscience",
        level="foundation",
        order=1,
    )
    db.add(q)
    db.commit()
    fetched = db.execute(select(QuizQuestion)).scalar_one()
    assert fetched.options[3] == "A satellite"
    assert fetched.correct_index == 0


def test_profile_upsert(db):
    crud.upsert_profile(
        db, "alice", discipline="information-engineering", level="foundation",
        weak_points=["python-basics"], goals=["pass course"], quiz_score=0.4,
    )
    db.commit()
    crud.upsert_profile(
        db, "alice", discipline="information-engineering", level="intermediate",
        weak_points=["neural-networks"], goals=["pass course"], quiz_score=0.7,
    )
    db.commit()
    rows = db.execute(select(LearnerProfile)).scalars().all()
    assert len(rows) == 1
    assert rows[0].level == "intermediate"
    assert rows[0].weak_points == ["neural-networks"]
    assert rows[0].updated_at is not None


def test_task_record_idempotent(db):
    crud.create_user(db, "bob")
    db.commit()
    assert crud.add_task_record(db, "bob", resource_id=3, kind="resource") is True
    db.commit()
    assert crud.add_task_record(db, "bob", resource_id=3, kind="resource") is False
    db.commit()
    count = db.execute(select(func.count()).select_from(TaskRecord)).scalar_one()
    assert count == 1


def test_resource_status_transitions(db):
    res = Resource(
        title="R", discipline="information-engineering", level="advanced",
        knowledge_points=[], uploaded_by="teacher1",
    )
    db.add(res)
    db.commit()
    rid = res.id
    crud.set_resource_status(db, rid, "approved", note="good")
    db.commit()
    crud.set_resource_status(db, rid, "rejected", note="wrong tags")
    db.commit()
    fetched = db.get(Resource, rid)
    assert fetched.status == "rejected"
    assert fetched.review_note == "wrong tags"
    assert fetched.reviewed_at is not None


def test_set_resource_status_missing_raises(db):
    with pytest.raises(ValueError):
        crud.set_resource_status(db, 999, "approved")


def test_qa_log_and_activity_log_roundtrip(db):
    crud.create_user(db, "carol")
    db.commit()
    qa = crud.add_qa_log(
        db, "carol", "What is El Nino?", "El Nino is...",
        citations=[{"resource_id": 1}], mode="filtered", latency_ms=1234.5, abstained=False,
    )
    act = crud.add_activity_log(db, "carol", "qa_ask", {"question": "What is El Nino?"})
    db.commit()
    assert db.get(QALog, qa.id).citations == [{"resource_id": 1}]
    assert db.get(ActivityLog, act.id).action == "qa_ask"


def test_list_resources_filters(db):
    approved = Resource(title="Approved A", discipline="meteorology-geoscience", level="foundation",
                        knowledge_points=[], status="approved", uploaded_by="t")
    pending = Resource(title="Pending A", discipline="meteorology-geoscience", level="foundation",
                       knowledge_points=[], status="pending", uploaded_by="t")
    other = Resource(title="Other B", discipline="information-engineering", level="advanced",
                     knowledge_points=[], status="approved", uploaded_by="t")
    db.add_all([approved, pending, other])
    db.commit()
    assert len(crud.list_resources(db)) == 3
    assert len(crud.list_resources(db, status="approved")) == 2
    assert len(crud.list_resources(db, discipline="meteorology-geoscience")) == 2
    assert len(crud.list_resources(db, status="approved", discipline="meteorology-geoscience")) == 1


def test_get_profile(db):
    assert crud.get_profile(db, "nobody") is None
    crud.upsert_profile(db, "alice", discipline="meteorology-geoscience", level="foundation",
                        weak_points=["atmosphere-basics"], goals=[], quiz_score=0.5)
    db.commit()
    profile = crud.get_profile(db, "alice")
    assert profile is not None
    assert profile.discipline == "meteorology-geoscience"


def test_build_engine_creates_db(tmp_path, monkeypatch):
    from app.config import Settings
    from app.db.session import build_engine, init_db
    monkeypatch.setenv("DB_PATH", str(tmp_path / "data" / "app.db"))
    engine = build_engine(Settings())
    init_db(engine)
    assert (tmp_path / "data" / "app.db").exists()
    with engine.connect() as conn:
        assert conn.execute(select(func.count()).select_from(User)).scalar_one() == 0
    engine.dispose()
