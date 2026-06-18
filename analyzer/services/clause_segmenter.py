import logging
import re
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

_JUNK_ONLY_RE = re.compile(r"^[\s\W_]*$")
_NUMBER_ONLY_RE = re.compile(r"^\s*\d+[\s\.,]*\s*$")
_PAGE_RE = re.compile(r"^\s*(page\s*)?\d+\s*$", re.IGNORECASE)

# numbered clauses like:
# 1. Title
# 3.1 Subclause
# 3.1.2 Nested
_NUMBERED_START = re.compile(r"^\s*(?:\d+\.\s+|\d+(?:\.\d+)+\s+)")

def _normalize(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def _is_junk(text: str) -> bool:
    if not text:
        return True
    t = text.strip()
    if len(t) <= 2:
        return True
    if _PAGE_RE.match(t):
        return True
    if _NUMBER_ONLY_RE.match(t):
        return True
    if _JUNK_ONLY_RE.match(t):
        return True
    if len(t.split()) < 2:
        return True
    return False

def _starts_numbered(line: str) -> bool:
    return bool(_NUMBERED_START.match((line or "").strip()))

def _looks_like_heading(line: str) -> bool:
    l = (line or "").strip()
    if not l:
        return False
    if _starts_numbered(l):
        return False
    if l.endswith("."):
        return False
    words = l.split()
    if len(words) > 10:
        return False
    if len(l) > 120:
        return False

    alpha_words = [w for w in words if re.sub(r"[^A-Za-z]+", "", w)]
    if not alpha_words:
        return False

    starts_caps = 0
    for w in alpha_words:
        cleaned = re.sub(r"[^A-Za-z]+", "", w)
        if cleaned and cleaned[0].isupper():
            starts_caps += 1
    ratio = starts_caps / max(1, len(alpha_words))

    return ratio >= 0.6

def _confidence(text: str) -> float:
    t = text.strip()
    if _is_junk(t):
        return 0.0
    score = 0.30
    lines = [x.strip() for x in t.split("\n") if x.strip()]
    if lines and _starts_numbered(lines[0]):
        score += 0.20
    if lines and _looks_like_heading(lines[0]):
        score += 0.10
    words = t.split()
    if len(words) >= 10:
        score += 0.20
    elif len(words) >= 5:
        score += 0.10
    if any(p in t for p in [".", ";", ":"]):
        score += 0.10
    if "\n" in t:
        score += 0.05
    return max(0.01, min(0.99, round(score, 2)))

def _merge_small_blocks(blocks: List[str], min_words: int = 18) -> List[str]:
    """
    Merge very small chunks into neighbors to avoid noisy segmentation.
    """
    out: List[str] = []
    buf = ""
    for b in blocks:
        b = _normalize(b)
        if not b or _is_junk(b):
            continue

        if not buf:
            buf = b
            continue

        if (
            len(buf.split()) < min_words
            and not _starts_numbered(buf)
            and not _starts_numbered(b)
        ):
            buf = _normalize(buf + "\n\n" + b)
        else:
            out.append(buf)
            buf = b

    if buf:
        out.append(buf)
    return out

def _segment_by_structure(text: str) -> List[str]:
    """
    Split by:
      - numbered clause starts
      - heading lines (followed by body)
    """
    lines = _normalize(text).split("\n")
    blocks: List[str] = []
    buf: List[str] = []

    def flush():
        nonlocal buf
        chunk = _normalize("\n".join(buf))
        buf = []
        if chunk and not _is_junk(chunk):
            blocks.append(chunk)

    for i, line in enumerate(lines):
        l = (line or "").rstrip()
        nxt = (lines[i + 1].strip() if i + 1 < len(lines) else "")

        if _is_junk(l):
            continue

        if _starts_numbered(l) and buf:
            flush()

        if _looks_like_heading(l) and nxt and not _looks_like_heading(nxt) and buf:
            flush()

        buf.append(l)

    flush()
    return blocks

def _segment_by_paragraphs(text: str) -> List[str]:
    """
    Fallback split on blank lines (double newline).
    """
    normalized = _normalize(text)
    if not normalized:
        return []
    parts = re.split(r"\n\s*\n", normalized)
    return [p.strip() for p in parts if p.strip()]

class ClauseSegmenter:
    @staticmethod
    def segment(text: str, *, merge_heading: bool = True) -> List[Dict[str, Any]]:
        normalized = _normalize(text)
        if not normalized:
            return []

        # 1) Try structure-based splitting (numbered + headings)
        blocks = _segment_by_structure(normalized)

        # 2) If that produced only 1 big chunk, fallback to paragraph splitting
        if len(blocks) <= 1:
            para_blocks = _segment_by_paragraphs(normalized)
            # use paragraphs only if they give better granularity
            if len(para_blocks) > len(blocks):
                blocks = para_blocks

        # 3) Merge tiny blocks (avoids noise)
        blocks = _merge_small_blocks(blocks, min_words=18)

        # 4) Merge doc TITLE into first clause (optional)
        merged_titles = []
        if merge_heading and len(blocks) >= 2:
            first = blocks[0].strip()
            if len(first.split()) <= 6 and first.upper() == first and not _starts_numbered(first):
                merged_titles.append(first)
                blocks[1] = first + "\n\n" + blocks[1]
                blocks = blocks[1:]

        if merged_titles:
            logger.info("Merged title(s) into clause 1: %s", merged_titles)

        results = []
        for idx, b in enumerate(blocks, start=1):
            results.append({"index": idx, "text": b, "confidence": _confidence(b)})
        return results
