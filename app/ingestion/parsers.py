"""Document parsing: extract plain text from supported file types."""
from pathlib import Path

TEXT_EXTENSIONS = {".txt", ".md"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | {".pdf", ".docx", ".pptx"}


class IngestionError(Exception):
    """Raised when a document cannot be parsed into usable text."""


def parse_document(path: Path) -> str:
    """Extract plain text from a document, dispatching on file extension."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(path)
    if ext == ".docx":
        return _parse_docx(path)
    if ext == ".pptx":
        return _parse_pptx(path)
    if ext in TEXT_EXTENSIONS:
        return _parse_text(path)
    raise IngestionError(f"Unsupported file type '{ext or '(none)'}' for '{path.name}'")


def _require_nonempty(text: str, name: str) -> str:
    text = text.strip()
    if not text:
        raise IngestionError(f"No text found in '{name}'")
    return text


def _parse_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    return _require_nonempty(text, path.name)


def _parse_pdf(path: Path) -> str:
    try:
        import pymupdf

        with pymupdf.open(path) as doc:
            pages = [page.get_text() for page in doc]
    except Exception as exc:  # noqa: BLE001 — wrap any parse failure
        raise IngestionError(f"Failed to parse PDF '{path.name}': {exc}") from exc
    return _require_nonempty("\n".join(pages), path.name)


def parse_document_with_pages(path: Path) -> str:
    """Parse a document; PDFs get [[PAGE:n]] markers before each page's text."""
    if path.suffix.lower() == ".pdf":
        try:
            import pymupdf

            with pymupdf.open(path) as doc:
                parts = []
                for number, page in enumerate(doc, start=1):
                    parts.append(f"[[PAGE:{number}]]")
                    parts.append(page.get_text())
        except Exception as exc:  # noqa: BLE001
            raise IngestionError(f"Failed to parse PDF '{path.name}': {exc}") from exc
        return _require_nonempty("\n".join(parts), path.name)
    return parse_document(path)


def _parse_docx(path: Path) -> str:
    try:
        from docx import Document

        doc = Document(path)
        paragraphs = [p.text for p in doc.paragraphs]
    except Exception as exc:  # noqa: BLE001
        raise IngestionError(f"Failed to parse DOCX '{path.name}': {exc}") from exc
    return _require_nonempty("\n".join(paragraphs), path.name)


def _parse_pptx(path: Path) -> str:
    try:
        from pptx import Presentation

        prs = Presentation(path)
        parts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
    except Exception as exc:  # noqa: BLE001
        raise IngestionError(f"Failed to parse PPTX '{path.name}': {exc}") from exc
    return _require_nonempty("\n".join(parts), path.name)
