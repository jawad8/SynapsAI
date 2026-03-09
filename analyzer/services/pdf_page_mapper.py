import re
from typing import List, Optional, Tuple

def _norm(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def build_anchor(text: str, max_len: int = 160) -> str:
    t = re.sub(r"\s+", " ", (text or "").strip())
    return t[:max_len]

def find_page_for_clause(pages: List[str], clause_text: str) -> Tuple[Optional[int], Optional[str]]:
    """
    MVP:
    - Build short anchor from clause
    - Search anchor in each page's extracted text
    Returns: (page_number_1_based, anchor_text)
    """
    if not pages or not clause_text:
        return None, None

    anchor = build_anchor(clause_text, 160)
    needle = _norm(anchor)
    if len(needle) < 12:
        return None, anchor

    for i, page_text in enumerate(pages, start=1):
        if needle in _norm(page_text):
            return i, anchor

    # fallback smaller anchor to survive extraction differences
    anchor2 = build_anchor(clause_text, 60)
    needle2 = _norm(anchor2)
    for i, page_text in enumerate(pages, start=1):
        if needle2 and needle2 in _norm(page_text):
            return i, anchor2

    return None, anchor