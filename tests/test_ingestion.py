"""Tests for document parsing and chunking."""
import pytest

from app.ingestion.chunker import chunk_text
from app.ingestion.parsers import IngestionError, parse_document


def test_parse_txt(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_text("The atmosphere is a layer of gases.", encoding="utf-8")
    assert "layer of gases" in parse_document(f)


def test_parse_md(tmp_path):
    f = tmp_path / "notes.md"
    f.write_text("# Topic\n\nSome markdown text here.", encoding="utf-8")
    assert "Some markdown text" in parse_document(f)


def test_parse_pdf_returns_text(tmp_path):
    import pymupdf

    f = tmp_path / "doc.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello atmosphere basics")
    doc.save(str(f))
    doc.close()
    assert "Hello atmosphere basics" in parse_document(f)


def test_parse_docx_returns_text(tmp_path):
    from docx import Document

    f = tmp_path / "doc.docx"
    doc = Document()
    doc.add_paragraph("Weather observation methods.")
    doc.save(str(f))
    assert "Weather observation" in parse_document(f)


def test_parse_pptx_returns_text(tmp_path):
    from pptx import Presentation

    f = tmp_path / "slides.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Synoptic patterns intro"
    prs.save(str(f))
    assert "Synoptic patterns" in parse_document(f)


def test_parse_corrupt_pdf_raises_ingestion_error(tmp_path):
    f = tmp_path / "broken.pdf"
    f.write_bytes(b"this is not a real pdf at all")
    with pytest.raises(IngestionError):
        parse_document(f)


def test_parse_empty_file_raises(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("", encoding="utf-8")
    with pytest.raises(IngestionError):
        parse_document(f)


def test_unsupported_ext_raises(tmp_path):
    f = tmp_path / "data.xyz"
    f.write_text("whatever", encoding="utf-8")
    with pytest.raises(IngestionError):
        parse_document(f)


def _paragraphs(text: str, n: int, para_len: int = 100) -> str:
    """Build n paragraphs each of para_len chars, separated by blank lines."""
    base = (text * (para_len // len(text) + 1))[:para_len]
    return "\n\n".join(base for _ in range(n))


def test_chunk_sizes_respected():
    text = _paragraphs("abcdefghij ", n=10)
    chunks = chunk_text(text, chunk_size=200, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 250 for c in chunks)


def test_chunk_overlap_preserves_context():
    text = _paragraphs("x", n=3)  # 3 paragraphs of 100 chars
    chunks = chunk_text(text, chunk_size=200, overlap=50)
    assert len(chunks) == 3
    for prev, nxt in zip(chunks, chunks[1:]):
        assert nxt[:50] == prev[-50:]


def test_chunk_long_paragraph_splits():
    text = "y" * 550
    chunks = chunk_text(text, chunk_size=200, overlap=0)
    assert len(chunks) == 3
    assert all(len(c) <= 200 for c in chunks)
    assert "".join(chunks).count("y") == 550


def test_chunk_empty_returns_empty():
    assert chunk_text("   ") == []
    assert chunk_text("") == []


def test_chunk_with_pages_assigns_and_strips_markers():
    from app.ingestion.chunker import chunk_with_pages

    text = (
        "[[PAGE:1]] First page paragraph one. First page paragraph two.\n\n"
        "[[PAGE:2]] Second page paragraph."
    )
    chunks = chunk_with_pages(text, chunk_size=1000, overlap=0)
    assert chunks
    assert chunks[0][1] == 1
    assert "[[PAGE:" not in chunks[0][0]
    assert any(page == 2 for _, page in chunks)
    assert all("[[PAGE:" not in chunk for chunk, _ in chunks)


def test_chunk_with_pages_no_markers_returns_none_pages():
    from app.ingestion.chunker import chunk_with_pages

    chunks = chunk_with_pages("Just plain text without markers.", chunk_size=500, overlap=0)
    assert chunks[0][1] is None


def test_parse_pdf_includes_page_markers(tmp_path):
    import pymupdf

    from app.ingestion.parsers import parse_document_with_pages

    f = tmp_path / "pages.pdf"
    doc = pymupdf.open()
    for page_text in ("First page content", "Second page content"):
        page = doc.new_page()
        page.insert_text((72, 72), page_text)
    doc.save(str(f))
    doc.close()
    text = parse_document_with_pages(f)
    assert "[[PAGE:1]]" in text
    assert "[[PAGE:2]]" in text
