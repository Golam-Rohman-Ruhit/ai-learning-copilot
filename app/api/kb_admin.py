"""Teacher endpoints: resource upload, listing, review/approval."""
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from sqlalchemy import select

from app.api.deps import get_db
from app.config import PROJECT_ROOT
from app.db import crud
from app.db.models import Resource
from fastapi.responses import FileResponse, Response

from app.ingestion.chunker import chunk_with_pages
from app.ingestion.parsers import (
    SUPPORTED_EXTENSIONS,
    IngestionError,
    parse_document,
    parse_document_with_pages,
)
from app.kb.auto_tag import suggest_tags
from app.kb.tags import validate_tags
from app.security import get_current_user, require_role
from scripts.seed_kb import SeedReport, load_manifests, seed_entries

from app.storage_budget import budget_bytes, check_budget, storage_message

router = APIRouter(tags=["kb-admin"])


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _used_bytes() -> int:
    return _dir_bytes(PROJECT_ROOT / "data") + _dir_bytes(PROJECT_ROOT / "chroma_db")


@router.get("/kb/storage")
def storage(
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    """Live storage meter against the hard budget (9.5 GB) with reminder."""
    used = _used_bytes()
    return {
        "used_bytes": used,
        "budget_bytes": int(budget_bytes(request.app.state.settings)),
        "message": storage_message(used, request.app.state.settings),
    }


def _resource_dict(r: Resource) -> dict:
    return {
        "id": r.id,
        "title": r.title,
        "discipline": r.discipline,
        "level": r.level,
        "knowledge_points": r.knowledge_points,
        "resource_type": r.resource_type,
        "source": r.source,
        "status": r.status,
        "review_note": r.review_note,
        "chunk_count": r.chunk_count,
        "uploaded_by": r.uploaded_by,
    }


@router.get("/resources")
def list_resources(
    discipline: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    rows = crud.list_resources(db, status=status, discipline=discipline)
    return [_resource_dict(r) for r in rows]


@router.post("/resources/upload")
async def upload_resource(
    file: UploadFile | None = File(None),
    title: str = Form(...),
    text: str = Form(""),
    discipline: str = Form(""),
    level: str = Form(""),
    knowledge_points: str = Form(""),
    resource_type: str = Form("document"),
    source: str = Form(""),
    auto_tag: bool = Form(False),
    auto_approve: bool = Form(False),
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    """Give it ANY document — a file OR pasted text. With auto_tag the system
    suggests discipline/level/KPs from the content; with auto_approve it chunks
    + indexes immediately."""
    if file is None and not text.strip():
        raise HTTPException(status_code=400, detail="Provide a file or text to upload")

    if file is not None:
        suffix = Path(file.filename or "upload").suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type '{suffix}'")
    else:
        suffix = ".txt"

    resource = Resource(
        title=title,
        discipline=discipline,
        level=level,
        knowledge_points=[],
        resource_type=resource_type,
        source=source,
        status="pending",
        uploaded_by=user["username"],
    )
    db.add(resource)
    db.flush()
    upload_dir = PROJECT_ROOT / "data" / "uploaded"
    upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = upload_dir / f"{resource.id}{suffix}"
    if file is not None:
        # Stream to disk in 1 MB chunks — multi-GB uploads never enter RAM.
        CHUNK_BYTES = 1024 * 1024
        with save_path.open("wb") as out:
            while chunk := await file.read(CHUNK_BYTES):
                out.write(chunk)
    else:
        save_path.write_text(text, encoding="utf-8")
    if save_path.stat().st_size == 0:
        save_path.unlink(missing_ok=True)
        db.rollback()
        raise HTTPException(status_code=400, detail="Empty content")
    ok, budget_message = check_budget(_used_bytes(), settings=request.app.state.settings)
    if not ok:
        save_path.unlink(missing_ok=True)
        db.rollback()
        raise HTTPException(status_code=413, detail=budget_message)
    try:
        parsed = parse_document_with_pages(save_path)
    except IngestionError as exc:
        save_path.unlink(missing_ok=True)
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    resource.file_path = str(save_path.relative_to(PROJECT_ROOT))

    kps = [kp.strip() for kp in knowledge_points.split(",") if kp.strip()]
    if auto_tag and not kps:
        suggestion = suggest_tags(parsed, request.app.state.store)
        if suggestion["discipline"] is None:
            save_path.unlink(missing_ok=True)
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail="Could not auto-tag this document — please set tags manually.",
            )
        discipline = suggestion["discipline"]
        level = suggestion["level"]
        kps = suggestion["knowledge_points"]
    if not kps:
        raise HTTPException(status_code=400, detail="knowledge_points must not be empty")
    ok, errors, _ = validate_tags(discipline, level, kps)
    if not ok:
        save_path.unlink(missing_ok=True)
        db.rollback()
        raise HTTPException(status_code=400, detail="; ".join(errors))
    resource.discipline = discipline
    resource.level = level
    resource.knowledge_points = kps

    if auto_approve:
        chunk_pages = chunk_with_pages(parsed)
        chunks = [chunk for chunk, _page in chunk_pages]
        pages = [page for _chunk, page in chunk_pages]
        request.app.state.store.delete_resource(resource.id)
        request.app.state.store.add_chunks(
            resource.id, resource.title, resource.discipline, resource.level,
            resource.knowledge_points, "approved", chunks, pages=pages,
        )
        resource.status = "approved"
        resource.chunk_count = len(chunks)
    crud.add_activity_log(
        db, user["username"], "resource_upload",
        {"title": title, "auto_tag": auto_tag, "auto_approve": auto_approve},
    )
    db.commit()
    return _resource_dict(resource)


@router.get("/kb/resource/{resource_id}/file")
def resource_file(
    resource_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Serve the readable source of an approved resource (page-exact reading)."""
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=404, detail="Approved resource not found")
    path = PROJECT_ROOT / resource.file_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="Source file missing")
    return FileResponse(path, media_type="application/octet-stream",
                        filename=f"{resource.title[:60]}{path.suffix}")


@router.get("/kb/resource/{resource_id}/page/{page}/image")
def resource_page_image(
    resource_id: int,
    page: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Render an approved resource's PDF page as a PNG preview."""
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=404, detail="Approved resource not found")
    path = PROJECT_ROOT / resource.file_path
    if path.suffix.lower() != ".pdf" or not path.exists():
        raise HTTPException(status_code=404, detail="Preview available for PDF sources only")
    try:
        import pymupdf

        doc = pymupdf.open(path)
        if page < 1 or page > len(doc):
            raise HTTPException(status_code=404, detail=f"Page {page} out of range")
        pixmap = doc[page - 1].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
        return Response(content=pixmap.tobytes("png"), media_type="image/png")
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Preview failed: {exc}")


@router.post("/kb/reseed")
def reseed(
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    """One-click batch import: index everything in the seed/open-corpus/teacher
    manifests that is not already in the KB. Idempotent."""
    ok, budget_message = check_budget(_used_bytes(), settings=request.app.state.settings)
    if not ok:
        raise HTTPException(status_code=413, detail=budget_message)
    existing_titles = {r.title for r in db.execute(select(Resource)).scalars().all()}
    report = seed_entries(db, request.app.state.store, load_manifests(), existing_titles, SeedReport())
    db.commit()
    return {
        "n_resources": report.n_resources,
        "n_cases": report.n_cases,
        "n_chunks": report.n_chunks,
        "n_skipped": report.n_skipped,
    }


class ReviewRequest(BaseModel):
    status: str
    note: str | None = None


class EditRequest(BaseModel):
    title: str | None = None
    discipline: str | None = None
    level: str | None = None
    knowledge_points: list[str] | None = None
    resource_type: str | None = None
    source: str | None = None


@router.patch("/resources/{resource_id}")
def edit_resource(
    resource_id: int,
    body: EditRequest,
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    """Tag editing: update metadata; approved resources are re-indexed with new tags."""
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    discipline = body.discipline or resource.discipline
    level = body.level or resource.level
    kps = body.knowledge_points if body.knowledge_points is not None else resource.knowledge_points
    if not kps:
        raise HTTPException(status_code=400, detail="knowledge_points must not be empty")
    ok, errors, _ = validate_tags(discipline, level, kps)
    if not ok:
        raise HTTPException(status_code=400, detail="; ".join(errors))
    resource.discipline = discipline
    resource.level = level
    resource.knowledge_points = list(kps)
    if body.title is not None:
        resource.title = body.title
    if body.resource_type is not None:
        resource.resource_type = body.resource_type
    if body.source is not None:
        resource.source = body.source
    if resource.status == "approved":
        try:
            text = parse_document_with_pages(PROJECT_ROOT / resource.file_path)
            chunk_pages = chunk_with_pages(text)
            chunks = [chunk for chunk, _page in chunk_pages]
            pages = [page for _chunk, page in chunk_pages]
            request.app.state.store.delete_resource(resource_id)
            request.app.state.store.add_chunks(
                resource.id, resource.title, resource.discipline,
                resource.level, resource.knowledge_points, "approved", chunks,
                pages=pages,
            )
            resource.chunk_count = len(chunks)
        except Exception as exc:  # noqa: BLE001 — revert tags on re-index failure
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Re-indexing failed: {exc}")
    crud.add_activity_log(
        db, user["username"], "resource_edit",
        {"resource_id": resource_id, "discipline": discipline, "level": level},
    )
    db.commit()
    return _resource_dict(resource)


@router.post("/resources/{resource_id}/review")
def review_resource(
    resource_id: int,
    body: ReviewRequest,
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    if body.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="status must be 'approved' or 'rejected'")
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    crud.set_resource_status(db, resource_id, body.status, note=body.note)
    db.commit()
    if body.status == "rejected":
        # Remove any previously indexed chunks so a rejected resource is
        # never retrieved or cited.
        request.app.state.store.delete_resource(resource_id)
    else:  # approved
        try:
            text = parse_document_with_pages(PROJECT_ROOT / resource.file_path)
            chunk_pages = chunk_with_pages(text)
            chunks = [chunk for chunk, _page in chunk_pages]
            pages = [page for _chunk, page in chunk_pages]
            # Re-index cleanly: delete first so stale/orphan chunks from a
            # previous approval never survive.
            request.app.state.store.delete_resource(resource_id)
            request.app.state.store.add_chunks(
                resource.id, resource.title, resource.discipline,
                resource.level, resource.knowledge_points, "approved", chunks,
                pages=pages,
            )
            resource.chunk_count = len(chunks)
            db.commit()
        except Exception as exc:  # noqa: BLE001 — revert to pending on any indexing failure
            crud.set_resource_status(
                db, resource_id, "pending", note=f"indexing failed: {exc}"
            )
            db.commit()
            raise HTTPException(status_code=500, detail=f"Indexing failed: {exc}")
    crud.add_activity_log(
        db, user["username"], "resource_review",
        {"resource_id": resource_id, "status": body.status},
    )
    db.commit()
    return _resource_dict(db.get(Resource, resource_id))
