"""Student UI — English-first Streamlit app over the REST API.

Run: streamlit run app/ui/student_app.py
"""
import os

import httpx
import streamlit as st

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
DISCIPLINES = ["meteorology-geoscience", "information-engineering"]
LEVELS = ["foundation", "intermediate", "advanced"]


def get_api() -> httpx.Client:
    # trust_env=False: the local API must bypass the Windows system proxy
    client = httpx.Client(base_url=API_BASE, timeout=60, trust_env=False)
    token = st.session_state.get("token")
    if token:
        client.headers["Authorization"] = f"Bearer {token}"
    return client


def render_login():
    st.title("🎓 AI Learning Copilot — Student")
    st.caption("Anonymous account — no real personal data is collected.")
    username = st.text_input("Username", placeholder="e.g. student_01")
    if st.button("Enter", type="primary") and username.strip():
        with get_api() as api:
            try:
                response = api.post("/auth/login", json={"username": username.strip()})
                response.raise_for_status()
            except httpx.HTTPError as exc:
                st.error(f"Cannot reach the backend at {API_BASE}: {exc}")
                return
        body = response.json()
        st.session_state["token"] = body["token"]
        st.session_state["username"] = body["username"]
        st.rerun()


def _render_answer(body):
    """Render a Q&A result from session state — survives page reruns."""
    if body["abstained"]:
        st.warning(body["text"])
        return
    st.markdown(body["text"])
    with st.expander(
        f"Sources ({len(body['citations'])}) — evidence {body['evidence_score']:.2f}"
    ):
        for i, citation in enumerate(body["citations"], start=1):
            page = citation.get("page", 0)
            page_text = f" — page {page}" if page else ""
            st.markdown(
                f"**[{i}] {citation['title']}** — chunk {citation['chunk_index']}{page_text}"
            )
            st.caption(citation["text_excerpt"])
            if page and st.toggle(
                f"Preview page {page}", key=f"prev_{citation['resource_id']}_{i}"
            ):
                with get_api() as api:
                    try:
                        preview = api.get(
                            f"/kb/resource/{citation['resource_id']}/page/{page}/image"
                        )
                        preview.raise_for_status()
                        st.image(preview.content, caption=f"{citation['title']} — p. {page}")
                    except httpx.HTTPError:
                        st.caption("Preview unavailable for this source.")
            if st.button(
                f"Read source page {page}" if page else "Read source",
                key=f"src_{citation['resource_id']}_{i}",
            ):
                with get_api() as api:
                    try:
                        source = api.get(f"/kb/resource/{citation['resource_id']}/file")
                        source.raise_for_status()
                    except httpx.HTTPError as exc:
                        st.error(f"Source unavailable: {exc}")
                        continue
                st.download_button(
                    f"Download {citation['title'][:40]}{page_text}",
                    data=source.content,
                    file_name=f"{citation['resource_id']}_p{page or 1}.pdf",
                    key=f"dl_{citation['resource_id']}_{i}",
                )


def render_ask():
    st.header("Ask a question")
    if st.session_state.get("last_answer"):
        _render_answer(st.session_state["last_answer"])
    question = st.text_area("Your question", placeholder="e.g. Why does wind blow?")
    discipline = st.selectbox("Discipline", DISCIPLINES, key="ask_discipline")
    mode = st.selectbox(
        "Mode", ["filtered", "baseline", "direct"], key="ask_mode",
        help="filtered = discipline-constrained, level/weak-point ranked RAG; "
             "baseline = plain vector RAG; direct = the LLM alone, no retrieval",
    )
    st.caption("Level adaptation is automatic — your profile level shapes the explanation.")
    if st.button("Ask", type="primary") and question.strip():
        with st.spinner("Thinking..."):
            with get_api() as api:
                try:
                    response = api.get("/qa/ask", params={
                        "question": question,
                        "discipline": discipline,
                        "mode": mode,
                    })
                    response.raise_for_status()
                except httpx.HTTPError as exc:
                    st.error(f"Backend error: {exc}")
                    return
        st.session_state["last_answer"] = response.json()
        st.rerun()


def render_quiz():
    st.header("Diagnostic quiz")
    discipline = st.selectbox("Discipline for the quiz", DISCIPLINES, key="quiz_discipline")
    goals = st.text_input("Learning goals (comma-separated)", "pass the course")
    if st.button("Load questions", key="load_quiz"):
        with get_api() as api:
            try:
                response = api.get("/quiz/questions", params={"discipline": discipline})
                response.raise_for_status()
            except httpx.HTTPError as exc:
                st.error(f"Backend error: {exc}")
                return
        st.session_state["quiz_questions"] = response.json()
        st.session_state["quiz_answers"] = {}
    questions = st.session_state.get("quiz_questions")
    if questions:
        st.info(f"{len(questions)} questions — answer all, then submit.")
        for q in questions:
            selected = st.radio(
                q["text"], q["options"], key=f"q_{q['id']}", index=None
            )
            if selected is not None:
                st.session_state["quiz_answers"][q["id"]] = q["options"].index(selected)
        if st.button("Submit quiz", type="primary"):
            answers = [
                {"question_id": qid, "selected_index": idx}
                for qid, idx in st.session_state["quiz_answers"].items()
            ]
            with get_api() as api:
                try:
                    response = api.post("/quiz/submit", json={
                        "discipline": discipline,
                        "goals": [g.strip() for g in goals.split(",") if g.strip()],
                        "answers": answers,
                    })
                    response.raise_for_status()
                except httpx.HTTPError as exc:
                    st.error(f"Backend error: {exc}")
                    return
            body = response.json()
            st.success(f"Score: {body['score']:.0%} → your level: **{body['level']}**")
            if body["weak_points"]:
                st.info("Weak knowledge points: " + ", ".join(body["weak_points"]))
            else:
                st.info("No weak points detected — well done!")


def render_profile():
    st.header("My profile")
    with get_api() as api:
        try:
            response = api.get("/profile")
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    if response.status_code == 404:
        st.info("No profile yet — take the diagnostic quiz first.")
        return
    body = response.json()
    st.markdown(f"**Discipline:** {body['discipline']}")
    st.markdown(f"**Level:** {body['level']}")
    st.markdown(f"**Goals:** {', '.join(body['goals'])}")
    weak = ", ".join(body["weak_points"]) if body["weak_points"] else "(none)"
    st.markdown(f"**Weak points:** {weak}")
    if body["quiz_score"] is not None:
        st.markdown(f"**Last quiz score:** {body['quiz_score']:.0%}")


def render_recommendations():
    st.header("Recommended resources")
    with get_api() as api:
        try:
            response = api.get("/recommendations")
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    if response.status_code == 404:
        st.info("Take the diagnostic quiz to get personalized recommendations.")
        return
    for item in response.json():
        breakdown = item["breakdown"]
        with st.container(border=True):
            st.markdown(
                f"**{item['title']}** — {item['discipline']} / {item['level']} / "
                f"{item['resource_type']}"
            )
            st.markdown(
                f"Score **{item['score']}** = 0.4·P({breakdown['P']}) + "
                f"0.4·K({breakdown['K']}) + 0.2·D({breakdown['D']})"
            )
            st.caption("Knowledge points: " + ", ".join(item["knowledge_points"]))
            if st.button("Read source", key=f"open_{item['resource_id']}"):
                with get_api() as api:
                    try:
                        source = api.get(f"/kb/resource/{item['resource_id']}/file")
                        source.raise_for_status()
                        preview = api.get(
                            f"/kb/resource/{item['resource_id']}/page/1/image"
                        )
                        if preview.status_code == 200:
                            st.image(preview.content, width=300,
                                     caption=f"{item['title']} — page 1")
                    except httpx.HTTPError as exc:
                        st.error(f"Source unavailable: {exc}")
                        continue
                st.download_button(
                    f"Download {item['title'][:40]}",
                    data=source.content,
                    file_name=f"resource_{item['resource_id']}.pdf",
                    key=f"dl_rec_{item['resource_id']}",
                )
            if st.button("Mark complete", key=f"done_{item['resource_id']}"):
                with get_api() as api:
                    try:
                        api.post(
                            "/tasks/complete",
                            json={"resource_id": item["resource_id"]},
                        ).raise_for_status()
                    except httpx.HTTPError as exc:
                        st.error(f"Backend error: {exc}")
                        continue
                st.toast("Recorded! Your profile was updated.")
                st.rerun()


def render_tasks():
    st.header("My completed tasks")
    with get_api() as api:
        try:
            response = api.get("/tasks")
            response.raise_for_status()
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    tasks = response.json()
    if not tasks:
        st.info("No completed tasks yet.")
    for task in tasks:
        st.markdown(
            f"- **{task['title']}** ({task['kind']}) — {task['completed_at'][:19]}"
        )


def main():
    st.set_page_config(page_title="AI Learning Copilot — Student", page_icon="🎓")
    if "token" not in st.session_state:
        render_login()
        return
    with st.sidebar:
        st.markdown(f"👤 **{st.session_state.get('username')}** (student)")
        page = st.radio(
            "Go to",
            ["Ask", "Diagnostic quiz", "My profile", "Recommendations", "My tasks"],
        )
        if st.button("Log out"):
            for key in ("token", "username", "quiz_questions", "quiz_answers"):
                st.session_state.pop(key, None)
            st.rerun()
    pages = {
        "Ask": render_ask,
        "Diagnostic quiz": render_quiz,
        "My profile": render_profile,
        "Recommendations": render_recommendations,
        "My tasks": render_tasks,
    }
    pages[page]()


main()
