"""Teacher UI — resource upload, review queue, resource table, logs.

Run: streamlit run app/ui/teacher_app.py
"""
import os
import sys
from pathlib import Path

import httpx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.kb.tags import TAG_DICT  # noqa: E402

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
DISCIPLINES = ["meteorology-geoscience", "information-engineering"]
LEVELS = ["foundation", "intermediate", "advanced"]
RESOURCE_TYPES = ["lecture", "textbook", "notes", "case"]


def get_api() -> httpx.Client:
    # trust_env=False: the local API must bypass the Windows system proxy
    client = httpx.Client(base_url=API_BASE, timeout=60, trust_env=False)
    token = st.session_state.get("token")
    if token:
        client.headers["Authorization"] = f"Bearer {token}"
    return client


def render_login():
    st.title("🧑‍🏫 AI Learning Copilot — Teacher")
    st.caption("Teachers: enter any name plus the teacher password.")
    username = st.text_input("Username", placeholder="e.g. Teacher Rahim")
    access_code = st.text_input("Teacher password", type="password")
    if st.button("Enter", type="primary") and username.strip():
        with get_api() as api:
            try:
                response = api.post(
                    "/auth/login",
                    json={"username": username.strip(), "access_code": access_code},
                )
                response.raise_for_status()
            except httpx.HTTPError as exc:
                st.error(f"Cannot reach the backend at {API_BASE}: {exc}")
                return
        body = response.json()
        if body["role"] != "teacher":
            st.error("Wrong teacher password — you are logged in as a student only.")
            return
        st.session_state["token"] = body["token"]
        st.session_state["username"] = body["username"]
        st.rerun()


def render_upload():
    st.header("Give it anything — file or pasted text")
    file = st.file_uploader(
        "Drop a file (PDF / DOCX / PPTX / MD / TXT)",
        type=["pdf", "docx", "pptx", "md", "txt"],
    )
    pasted = st.text_area(
        "…or type/paste text directly",
        placeholder="Paste any text here — the system will parse, chunk, index and tag it.",
        height=140,
    )
    title = st.text_input("Title")
    smart = st.toggle("Smart upload — auto-detect tags from the content", value=True)
    index_now = st.toggle("Index immediately (skip review queue)", value=False)
    if not smart:
        discipline = st.selectbox("Discipline", DISCIPLINES, key="up_discipline")
        level = st.selectbox("Level", LEVELS, key="up_level")
        allowed_kps = TAG_DICT.get(discipline, {}).get(level, [])
        kps = st.multiselect("Knowledge points", options=allowed_kps)
        resource_type = st.selectbox("Resource type", RESOURCE_TYPES)
        source = st.text_input("Source (author, course, license)", "")
    can_submit = (file is not None or pasted.strip()) and title.strip()
    if st.button("Process & upload", type="primary", disabled=not can_submit):
        files = None
        if file is not None:
            files = {"file": (file.name, file.getvalue(), file.type or "text/plain")}
        data = {
            "title": title,
            "text": pasted,
            "auto_tag": "true" if smart else "false",
            "auto_approve": "true" if index_now else "false",
        }
        if not smart:
            data.update({
                "discipline": discipline,
                "level": level,
                "knowledge_points": ",".join(kps),
                "resource_type": resource_type,
                "source": source,
            })
        with st.spinner("Parsing → chunking → vector indexing → tagging…"):
            with get_api() as api:
                try:
                    response = api.post("/resources/upload", files=files, data=data)
                except httpx.HTTPError as exc:
                    st.error(f"Backend error: {exc}")
                    return
        if response.status_code != 200:
            st.error(f"{response.status_code}: {response.json().get('detail')}")
            return
        body = response.json()
        st.success(
            f"Done — status **{body['status']}**, {body['chunk_count']} chunks indexed. "
            f"Tags: {body['discipline']} / {body['level']} / "
            f"{', '.join(body['knowledge_points'])}"
        )


def render_batch_import():
    st.header("Batch import (books & papers)")
    with get_api() as api:
        try:
            meter = api.get("/kb/storage").json()
        except httpx.HTTPError:
            meter = None
    if meter:
        percent = 100.0 * meter["used_bytes"] / meter["budget_bytes"]
        st.progress(min(percent / 100.0, 1.0))
        st.caption(meter["message"])
        if percent >= 90:
            st.error("⚠️ Hard 9.5 GB limit approaching — importing is blocked.")
    st.caption(
        "Drop files + a manifest.json into `data/teacher_materials/` (or add open "
        "corpus entries), then click below. New resources are indexed automatically; "
        "existing titles are skipped (idempotent)."
    )
    if st.button("Import all batch materials", type="primary"):
        with st.spinner("Parsing, chunking and embedding (GPU-accelerated)..."):
            with get_api() as api:
                try:
                    response = api.post("/kb/reseed")
                except httpx.HTTPError as exc:
                    st.error(f"Backend error: {exc}")
                    return
        if response.status_code != 200:
            st.error(f"{response.status_code}: {response.json().get('detail')}")
            return
        body = response.json()
        st.success(
            f"Imported {body['n_resources']} resources "
            f"({body['n_cases']} case tasks, {body['n_chunks']} chunks), "
            f"skipped {body['n_skipped']} invalid entries."
        )


def _review_action(resource_id: int, status: str, note: str):
    with get_api() as api:
        try:
            response = api.post(
                f"/resources/{resource_id}/review",
                json={"status": status, "note": note},
            )
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    if response.status_code != 200:
        st.error(f"{response.status_code}: {response.json().get('detail')}")
        return
    st.rerun()


def render_review():
    st.header("Review queue")
    with get_api() as api:
        try:
            response = api.get("/resources", params={"status": "pending"})
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    pending = response.json() if response.status_code == 200 else []
    if not pending:
        st.info("Nothing pending review.")
    for resource in pending:
        with st.container(border=True):
            st.markdown(
                f"**{resource['title']}** — {resource['discipline']} / "
                f"{resource['level']} / {resource['resource_type']}"
            )
            st.caption("Knowledge points: " + ", ".join(resource["knowledge_points"]))
            st.caption(
                f"Source: {resource['source'] or '(none)'} — uploaded by {resource['uploaded_by']}"
            )
            if st.toggle("Preview source content", key=f"preview_review_{resource['id']}"):
                with get_api() as api:
                    try:
                        page_image = api.get(
                            f"/kb/resource/{resource['id']}/page/1/image"
                        )
                        if page_image.status_code == 200:
                            st.image(page_image.content, width=320,
                                     caption=f"{resource['title']} — page 1")
                    except httpx.HTTPError:
                        pass
                    try:
                        source = api.get(f"/kb/resource/{resource['id']}/file")
                        source.raise_for_status()
                        st.download_button(
                            f"Download {resource['title'][:40]}",
                            data=source.content,
                            file_name=f"review_{resource['id']}.pdf",
                            key=f"review_dl_{resource['id']}",
                        )
                    except httpx.HTTPError:
                        st.caption("Full source unavailable (non-PDF or pending file).")
            note = st.text_input("Review note", key=f"note_{resource['id']}")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Approve", key=f"appr_{resource['id']}", type="primary"):
                    _review_action(resource["id"], "approved", note)
            with col2:
                if st.button("❌ Reject", key=f"rej_{resource['id']}"):
                    _review_action(resource["id"], "rejected", note)


def _save_edit(resource_id: int, title: str, discipline: str, level: str, kps: list[str]):
    with get_api() as api:
        try:
            response = api.patch(
                f"/resources/{resource_id}",
                json={"title": title, "discipline": discipline, "level": level,
                      "knowledge_points": kps},
            )
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    if response.status_code != 200:
        st.error(f"{response.status_code}: {response.json().get('detail')}")
        return
    st.toast("Tags updated — re-indexed.")
    st.rerun()


def render_resources():
    st.header("All resources")
    discipline = st.selectbox("Filter by discipline", ["(all)"] + DISCIPLINES, key="res_discipline")
    status = st.selectbox("Filter by status", ["(all)", "pending", "approved", "rejected"], key="res_status")
    params = {}
    if discipline != "(all)":
        params["discipline"] = discipline
    if status != "(all)":
        params["status"] = status
    with get_api() as api:
        try:
            response = api.get("/resources", params=params or None)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    resources = response.json()
    st.dataframe(resources, use_container_width=True)
    st.subheader("Tag editing")
    selected_title = st.selectbox("Resource to edit", [r["title"] for r in resources])
    if selected_title:
        resource = next(r for r in resources if r["title"] == selected_title)
        with st.expander(f"Edit tags — {resource['title']} (id {resource['id']})"):
            new_title = st.text_input("Title", value=resource["title"], key=f"edit_title_{resource['id']}")
            new_discipline = st.selectbox(
                "Discipline", DISCIPLINES,
                index=DISCIPLINES.index(resource["discipline"]) if resource["discipline"] in DISCIPLINES else 0,
                key=f"edit_disc_{resource['id']}",
            )
            new_level = st.selectbox(
                "Level", LEVELS,
                index=LEVELS.index(resource["level"]) if resource["level"] in LEVELS else 0,
                key=f"edit_level_{resource['id']}",
            )
            allowed_kps = TAG_DICT.get(new_discipline, {}).get(new_level, [])
            new_kps = st.multiselect(
                "Knowledge points", options=allowed_kps,
                default=[kp for kp in resource["knowledge_points"] if kp in allowed_kps],
                key=f"edit_kps_{resource['id']}",
            )
            if st.button("Save changes", key=f"save_{resource['id']}", type="primary"):
                _save_edit(resource["id"], new_title, new_discipline, new_level, new_kps)


def render_logs():
    st.header("Recent logs")
    with get_api() as api:
        try:
            response = api.get("/logs", params={"limit": 50})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            st.error(f"Backend error: {exc}")
            return
    body = response.json()
    st.subheader("Q&A logs")
    if body["qa_logs"]:
        st.dataframe(body["qa_logs"], use_container_width=True)
    else:
        st.caption("No Q&A yet.")
    st.subheader("Activity logs")
    if body["activity_logs"]:
        st.dataframe(body["activity_logs"], use_container_width=True)
    else:
        st.caption("No activity yet.")


def main():
    st.set_page_config(page_title="AI Learning Copilot — Teacher", page_icon="🧑‍🏫")
    if "token" not in st.session_state:
        render_login()
        return
    with st.sidebar:
        st.markdown(f"👤 **{st.session_state.get('username')}** (teacher)")
        page = st.radio("Go to", ["Upload", "Batch import", "Review queue", "All resources", "Logs"])
        if st.button("Log out"):
            for key in ("token", "username"):
                st.session_state.pop(key, None)
            st.rerun()
    pages = {
        "Upload": render_upload,
        "Batch import": render_batch_import,
        "Review queue": render_review,
        "All resources": render_resources,
        "Logs": render_logs,
    }
    pages[page]()


main()
