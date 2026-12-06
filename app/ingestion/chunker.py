"""Text chunking with paragraph-aware packing and overlap."""
import re

PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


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
