"""API tests — the Experiment C functional test suite (10+ cases)."""
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from tests.fakes import FakeEmbeddings


class FakeLLM:
    def __init__(self, answer="Answer citing [1]."):
        self.answer = answer
        self.calls = []

    def __call__(self, messages):
        self.calls.append(messages)
        return self.answer


TEACHER_CODE = "test-code"


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("TEACHER_ACCESS_CODE", TEACHER_CODE)
    settings = Settings(_env_file=None)  # hermetic — never reads the real .env
    from app.main import create_app

    return create_app(settings=settings, store=None, embedding_fn=FakeEmbeddings(), llm=FakeLLM())


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def login(client, username, access_code=""):
    response = client.post("/auth/login", json={"username": username, "access_code": access_code})
    assert response.status_code == 200
    return response.json()["token"]


def student_headers(client, name="stu1"):
    return {"Authorization": f"Bearer {login(client, name)}"}


def teacher_headers(client, name="Teacher Rahim"):
    """Any username works for teachers — the access code is the gate."""
    return {"Authorization": f"Bearer {login(client, name, access_code=TEACHER_CODE)}"}


def upload(client, headers, content=b"alpha weather systems explained", title="T1", **extra):
    data = {
        "title": title,
        "discipline": extra.get("discipline", "meteorology-geoscience"),
        "level": extra.get("level", "foundation"),
        "knowledge_points": extra.get("knowledge_points", "atmosphere-basics"),
        "resource_type": extra.get("resource_type", "lecture"),
        "source": extra.get("source", "teacher"),
    }
    return client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("notes.txt", content, "text/plain")},
        data=data,
    )


def test_login_creates_student(client):
    token = login(client, "stu1")
    assert token
    response = client.get("/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404  # no profile yet, but authenticated


def test_login_teacher_role(client):
    token = login(client, "Teacher Rahim", access_code=TEACHER_CODE)
    response = client.get("/logs", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200  # teacher role granted by the code


def test_upload_requires_teacher(client):
    response = upload(client, student_headers(client))
    assert response.status_code == 403


def test_upload_invalid_tags_rejected(client):
    response = upload(client, teacher_headers(client), discipline="chemistry")
    assert response.status_code == 400


def test_upload_empty_kps_rejected(client):
    response = upload(client, teacher_headers(client), knowledge_points=" , ")
    assert response.status_code == 400


def test_upload_pending_not_searchable_then_approved_searchable(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Weather Notes")
    assert up.status_code == 200
    resource_id = up.json()["id"]
    assert up.json()["status"] == "pending"

    ask = client.get(
        "/qa/ask",
        params={"question": "alpha question", "discipline": "meteorology-geoscience"},
        headers=student_headers(client),
    )
    assert ask.status_code == 200
    assert ask.json()["abstained"] is True  # pending resource not in store

    review = client.post(
        f"/resources/{resource_id}/review",
        json={"status": "approved", "note": "ok"},
        headers=headers,
    )
    assert review.status_code == 200
    assert review.json()["status"] == "approved"

    ask2 = client.get(
        "/qa/ask",
        params={"question": "alpha question", "discipline": "meteorology-geoscience"},
        headers=student_headers(client),
    )
    assert ask2.status_code == 200
    body = ask2.json()
    assert body["abstained"] is False
    assert body["citations"], "approved resource must be cited"


def test_qa_direct_mode_answers_without_citations(client):
    """The website's third mode: direct LLM (no retrieval, no citations)."""
    ask = client.get(
        "/qa/ask", params={"question": "What is weather?", "mode": "direct",
                           "discipline": "meteorology-geoscience"},
        headers=student_headers(client, "stu_direct"),
    )
    assert ask.status_code == 200
    body = ask.json()
    assert body["abstained"] is False
    assert body["mode"] == "direct"
    assert body["text"] == "Answer citing [1]."  # FakeLLM, retrieval skipped
    assert body["citations"] == []


def test_qa_abstains_no_kb(client):
    response = client.get(
        "/qa/ask",
        params={"question": "anything", "discipline": "meteorology-geoscience"},
        headers=student_headers(client),
    )
    assert response.status_code == 200
    assert response.json()["abstained"] is True


def test_quiz_submit_updates_profile(client):
    headers = student_headers(client)
    questions = client.get(
        "/quiz/questions", params={"discipline": "information-engineering"}, headers=headers
    ).json()
    assert questions
    from app.profile.quiz import _load_full_questions

    full = [q for q in _load_full_questions() if q["discipline"] == "information-engineering"]
    answers = [
        {"question_id": q["id"], "selected_index": q["correct_index"]} for q in full
    ]
    response = client.post(
        "/quiz/submit",
        json={"discipline": "information-engineering", "goals": ["learn AI"], "answers": answers},
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["level"] == "advanced"
    assert body["score"] == pytest.approx(1.0)

    profile = client.get("/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["level"] == "advanced"
    assert profile.json()["discipline"] == "information-engineering"


def test_recommendations_ranked(client):
    headers = teacher_headers(client)
    for title, kp in [
        ("Weather Basics", "atmosphere-basics,weather-observation"),
        ("Advanced Radar", "radar-satellite-analysis"),
    ]:
        up = upload(client, headers, title=title, knowledge_points=kp,
                   level="foundation" if title == "Weather Basics" else "advanced")
        assert up.status_code == 200
        client.post(
            f"/resources/{up.json()['id']}/review",
            json={"status": "approved"}, headers=headers,
        )
    student = student_headers(client, "stu2")
    client.post(
        "/quiz/submit",
        json={
            "discipline": "meteorology-geoscience",
            "goals": ["pass"],
            "answers": [],  # no answers -> foundation + no weak points
        },
        headers=student,
    )
    recs = client.get("/recommendations", headers=student)
    assert recs.status_code == 200
    body = recs.json()
    assert body
    scores = [r["score"] for r in body]
    assert scores == sorted(scores, reverse=True)
    assert all("breakdown" in r for r in body)


def test_task_complete_idempotent(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Task Resource")
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    student = student_headers(client, "stu3")
    first = client.post("/tasks/complete", json={"resource_id": rid}, headers=student)
    assert first.status_code == 200
    assert first.json()["recorded"] is True
    second = client.post("/tasks/complete", json={"resource_id": rid}, headers=student)
    assert second.status_code == 200
    assert second.json()["recorded"] is False


def test_task_list_returns_completed(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Tracked Task")
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    student = student_headers(client, "stu4")
    client.post("/tasks/complete", json={"resource_id": rid}, headers=student)
    tasks = client.get("/tasks", headers=student)
    assert tasks.status_code == 200
    body = tasks.json()
    assert len(body) == 1
    assert body[0]["resource_id"] == rid
    assert body[0]["title"] == "Tracked Task"


def test_logs_teacher_only(client):
    assert client.get("/logs", headers=student_headers(client)).status_code == 403
    assert client.get("/logs", headers=teacher_headers(client)).status_code == 200


def test_bad_token_401(client):
    response = client.get("/profile", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_review_reject_never_indexed(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Rejected Notes")
    rid = up.json()["id"]
    review = client.post(f"/resources/{rid}/review", json={"status": "rejected", "note": "wrong tags"}, headers=headers)
    assert review.status_code == 200
    ask = client.get(
        "/qa/ask",
        params={"question": "alpha question", "discipline": "meteorology-geoscience"},
        headers=student_headers(client),
    )
    assert ask.json()["abstained"] is True


def test_upload_streams_large_file(client):
    """Large uploads (>1GB supported) must stream to disk, not blow up RAM."""
    headers = teacher_headers(client)
    content = b"alpha streamed content " * 50000  # ~1.1 MB
    response = client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("big_notes.txt", content, "text/plain")},
        data={
            "title": "Big Streamed File", "discipline": "meteorology-geoscience",
            "level": "foundation", "knowledge_points": "atmosphere-basics",
            "resource_type": "lecture", "source": "test",
        },
    )
    assert response.status_code == 200
    import os

    saved = os.path.join(os.path.dirname(os.path.abspath("app")), "data", "uploaded",
                         f"{response.json()['id']}.txt")
    assert os.path.exists(saved)
    assert os.path.getsize(saved) == len(content)


def test_upload_auto_tag_suggests_metadata(client):
    """Teacher gives ANY file with no tags — the system suggests discipline/level/KPs."""
    headers = teacher_headers(client)
    content = b"alpha The atmosphere and weather: air pressure, wind, clouds, humidity, precipitation."
    response = client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("auto.txt", content, "text/plain")},
        data={"title": "Auto Tagged Doc", "auto_tag": "true"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending"
    assert body["discipline"] in ("meteorology-geoscience", "information-engineering")
    assert body["knowledge_points"]


def test_upload_auto_tag_and_index_now(client):
    """One-click path: auto-tag + index immediately (approved, searchable at once)."""
    headers = teacher_headers(client)
    content = b"alpha The atmosphere and weather: air pressure, wind, clouds, humidity, precipitation."
    response = client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("fast.txt", content, "text/plain")},
        data={"title": "Fast Indexed Doc", "auto_tag": "true", "auto_approve": "true"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "approved"
    assert body["chunk_count"] >= 1
    ask = client.get(
        "/qa/ask", params={"question": "alpha weather", "discipline": body["discipline"]},
        headers=student_headers(client, "stu_fast"),
    )
    assert ask.json()["abstained"] is False


def test_upload_text_direct_paste(client):
    """Teacher can type/paste ANY text — no file needed; same pipeline."""
    headers = teacher_headers(client)
    text = "alpha The atmosphere and weather systems: air pressure, wind and clouds. " * 5
    response = client.post(
        "/resources/upload",
        headers=headers,
        data={
            "title": "Pasted Text Doc", "text": text,
            "auto_tag": "true", "auto_approve": "true",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "approved"
    assert body["chunk_count"] >= 1
    ask = client.get(
        "/qa/ask", params={"question": "alpha weather", "discipline": body["discipline"]},
        headers=student_headers(client, "stu_paste"),
    )
    assert ask.json()["abstained"] is False


def test_upload_without_file_or_text_rejected(client):
    response = client.post(
        "/resources/upload",
        headers=teacher_headers(client),
        data={"title": "Nothing"},
    )
    assert response.status_code == 400


def test_qa_citations_include_pages_and_source_file(client):
    """Citations must carry the PDF page so students can read the source."""
    import io

    import pymupdf

    pdf_buf = io.BytesIO()
    doc = pymupdf.open()
    for text in ("alpha First page about weather.", "alpha Second page about clouds."):
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(pdf_buf)
    doc.close()

    headers = teacher_headers(client)
    up = client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("pages.pdf", pdf_buf.getvalue(), "application/pdf")},
        data={"title": "Paged Doc", "knowledge_points": "atmosphere-basics",
              "discipline": "meteorology-geoscience", "level": "foundation",
              "auto_approve": "true"},
    )
    assert up.status_code == 200
    rid = up.json()["id"]
    ask = client.get(
        "/qa/ask", params={"question": "alpha clouds", "discipline": "meteorology-geoscience"},
        headers=student_headers(client, "stu_pages"),
    )
    body = ask.json()
    assert body["abstained"] is False
    assert any(c.get("page", 0) >= 1 for c in body["citations"])

    source = client.get(f"/kb/resource/{rid}/file", headers=student_headers(client, "stu_pages"))
    assert source.status_code == 200
    assert source.content  # readable source bytes


def test_page_preview_renders_png(client):
    """Students see the actual book page as an image preview."""
    import io

    import pymupdf

    pdf_buf = io.BytesIO()
    doc = pymupdf.open()
    for text in ("alpha First page.", "alpha Second page."):
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(pdf_buf)
    doc.close()

    headers = teacher_headers(client)
    up = client.post(
        "/resources/upload",
        headers=headers,
        files={"file": ("preview.pdf", pdf_buf.getvalue(), "application/pdf")},
        data={"title": "Preview Doc", "knowledge_points": "atmosphere-basics",
              "discipline": "meteorology-geoscience", "level": "foundation",
              "auto_approve": "true"},
    )
    assert up.status_code == 200
    rid = up.json()["id"]
    preview = client.get(
        f"/kb/resource/{rid}/page/2/image",
        headers=student_headers(client, "stu_prev"),
    )
    assert preview.status_code == 200
    assert preview.content[:4] == b"\x89PNG"
    missing = client.get(f"/kb/resource/{rid}/page/99/image", headers=student_headers(client, "stu_prev"))
    assert missing.status_code == 404


def test_source_file_student_only_and_approved_only(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Pending Source")
    rid = up.json()["id"]
    student = student_headers(client, "stu_src")
    assert client.get(f"/kb/resource/{rid}/file", headers=student).status_code == 404
    assert client.get(f"/kb/resource/{rid}/file").status_code == 401
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    assert client.get(f"/kb/resource/{rid}/file", headers=student).status_code == 200
    # teachers need the same access to inspect sources before review decisions
    assert client.get(f"/kb/resource/{rid}/file", headers=headers).status_code == 200


def test_weak_point_removed_only_after_two_covering_completions(client):
    """Cautious rule: one completion is not mastery — two covering resources are."""
    headers = teacher_headers(client)
    created = []
    for title in ("Cover One", "Cover Two"):
        up = upload(client, headers, title=title, knowledge_points="atmosphere-basics",
                    discipline="meteorology-geoscience", level="foundation")
        rid = up.json()["id"]
        client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
        created.append(rid)
    student = student_headers(client, "stu_cautious")
    client.post(
        "/quiz/submit",
        json={
            "discipline": "meteorology-geoscience", "goals": [],
            "answers": [{"question_id": 9, "selected_index": 0},
                        {"question_id": 10, "selected_index": 1}],  # 1/2 correct on both KPs
        },
        headers=student,
    )
    profile = client.get("/profile", headers=student).json()
    assert "atmosphere-basics" in profile["weak_points"]
    client.post("/tasks/complete", json={"resource_id": created[0]}, headers=student)
    profile = client.get("/profile", headers=student).json()
    assert "atmosphere-basics" in profile["weak_points"]  # one completion: still weak
    client.post("/tasks/complete", json={"resource_id": created[1]}, headers=student)
    profile = client.get("/profile", headers=student).json()
    assert "atmosphere-basics" not in profile["weak_points"]  # two completions: mastered


def test_batch_reseed_endpoint(client):
    headers = teacher_headers(client)
    response = client.post("/kb/reseed", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["n_resources"] >= 30
    second = client.post("/kb/reseed", headers=headers)
    assert second.status_code == 200
    assert second.json()["n_resources"] == 0  # idempotent


def test_batch_reseed_teacher_only(client):
    response = client.post("/kb/reseed", headers=student_headers(client, "stu9"))
    assert response.status_code == 403


def test_unauthenticated_401(client):
    assert client.get("/profile").status_code == 401
    assert client.get("/recommendations").status_code == 401
    assert client.get("/logs").status_code == 401


def test_reject_after_approve_stops_serving_chunks(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Rejectable")
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    student = student_headers(client, "stu5")
    ask = client.get(
        "/qa/ask", params={"question": "alpha", "discipline": "meteorology-geoscience"},
        headers=student,
    )
    assert ask.json()["abstained"] is False
    client.post(f"/resources/{rid}/review", json={"status": "rejected", "note": "bad"}, headers=headers)
    ask2 = client.get(
        "/qa/ask", params={"question": "alpha", "discipline": "meteorology-geoscience"},
        headers=student,
    )
    assert ask2.json()["abstained"] is True


def test_reapprove_does_not_duplicate_chunks(client, app):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Twice Approved")
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    client.post(f"/resources/{rid}/review", json={"status": "rejected"}, headers=headers)
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    assert app.state.store.count() == 1  # one chunk, indexed once


def test_cross_discipline_question_answered_for_profiled_student(client):
    headers = teacher_headers(client)
    up = upload(
        client, headers, title="Code Notes",
        discipline="information-engineering", level="foundation",
        knowledge_points="python-basics",
    )
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    student = student_headers(client, "stu7")
    client.post(
        "/quiz/submit",
        json={"discipline": "meteorology-geoscience", "goals": [], "answers": []},
        headers=student,
    )
    ask = client.get(
        "/qa/ask", params={"question": "alpha question", "discipline": "information-engineering"},
        headers=student,
    )
    assert ask.json()["abstained"] is False


def test_teacher_cannot_use_student_endpoints(client):
    headers = teacher_headers(client)
    assert client.get("/profile", headers=headers).status_code == 403
    assert client.get("/recommendations", headers=headers).status_code == 403
    assert client.get("/tasks", headers=headers).status_code == 403
    assert client.post("/tasks/complete", json={"resource_id": 1}, headers=headers).status_code == 403
    assert client.get(
        "/qa/ask", params={"question": "q", "discipline": "meteorology-geoscience"},
        headers=headers,
    ).status_code == 403
    assert client.get(
        "/quiz/questions", params={"discipline": "information-engineering"},
        headers=headers,
    ).status_code == 403
    assert client.post(
        "/quiz/submit", json={"discipline": "information-engineering", "answers": []},
        headers=headers,
    ).status_code == 403


def test_edit_tags_reindexes(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Tag Editable")
    rid = up.json()["id"]
    client.post(f"/resources/{rid}/review", json={"status": "approved"}, headers=headers)
    edit = client.patch(
        f"/resources/{rid}",
        json={"discipline": "information-engineering", "level": "foundation",
              "knowledge_points": ["python-basics"]},
        headers=headers,
    )
    assert edit.status_code == 200
    student = student_headers(client, "stu8")
    ask_new = client.get(
        "/qa/ask", params={"question": "alpha", "discipline": "information-engineering"},
        headers=student,
    )
    assert ask_new.json()["abstained"] is False
    ask_old = client.get(
        "/qa/ask", params={"question": "alpha", "discipline": "meteorology-geoscience"},
        headers=student,
    )
    assert ask_old.json()["abstained"] is True  # old metadata gone


def test_edit_invalid_tags_rejected(client):
    headers = teacher_headers(client)
    up = upload(client, headers, title="Edit Invalid")
    rid = up.json()["id"]
    edit = client.patch(
        f"/resources/{rid}",
        json={"discipline": "chemistry"},
        headers=headers,
    )
    assert edit.status_code == 400
