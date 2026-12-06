"""Text chunking with paragraph-aware packing and overlap."""
import re

PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


PAGE_MARKER = re.compile(r"\[\[PAGE:(\d+)\]\]")


def chunk_with_pages(
    text: str, chunk_size: int = 500, overlap: int = 100
) -> list[tuple[str, int | None]]:
    """Chunk text carrying [[PAGE:n]] markers (from PDF parsing).

    Returns (chunk, start_page) pairs; markers are stripped. Documents without
    markers yield start_page=None.
    """
    text = text.strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in PARAGRAPH_SPLIT.split(text) if p.strip()]
    tagged: list[tuple[int | None, str]] = []
    current_page: int | None = None
    saw_marker = False
    for para in paragraphs:
        match = PAGE_MARKER.search(para)
        if match:
            saw_marker = True
            current_page = int(match.group(1))
            para = PAGE_MARKER.sub("", para).strip()
            if not para:
                continue
        tagged.append((current_page if saw_marker else None, para))

    packed: list[tuple[str, int | None]] = []
    current = ""
    current_start_page = tagged[0][0] if tagged else None
    for page, para in tagged:
        while len(para) > chunk_size:
            if current:
                packed.append((current, current_start_page))
                current = ""
            packed.append((para[:chunk_size], page))
            para = para[chunk_size:]
        if current and len(current) + 1 + len(para) > chunk_size:
            packed.append((current, current_start_page))
            current = ""
            current_start_page = page
        if not current:
            current_start_page = page
        current = f"{current}\n{para}" if current else para
    if current:
        packed.append((current, current_start_page))

    if overlap <= 0 or len(packed) < 2:
        return packed
    overlapped = [packed[0]]
    for (prev_text, _prev_page), (nxt_text, nxt_page) in zip(packed, packed[1:]):
        overlapped.append((prev_text[-overlap:] + nxt_text, nxt_page))
    return overlapped


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into chunks of at most chunk_size chars (plus overlap prefix).

    Paragraphs are kept whole where possible; over-long paragraphs are hard-split.
    Every chunk after the first is prefixed with the previous chunk's tail of
    `overlap` characters so adjacent chunks share context.
    """
    text = text.strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in PARAGRAPH_SPLIT.split(text) if p.strip()]

    packed: list[str] = []
    current = ""
    for para in paragraphs:
        while len(para) > chunk_size:
            if current:
                packed.append(current)
                current = ""
            packed.append(para[:chunk_size])
            para = para[chunk_size:]
        if current and len(current) + 1 + len(para) > chunk_size:
            packed.append(current)
            current = ""
        current = f"{current}\n{para}" if current else para
    if current:
        packed.append(current)

    if overlap <= 0 or len(packed) < 2:
        return packed
    overlapped = [packed[0]]
    for prev, nxt in zip(packed, packed[1:]):
        overlapped.append(prev[-overlap:] + nxt)
    return overlapped
