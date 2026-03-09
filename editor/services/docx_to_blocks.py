from dataclasses import dataclass
from typing import List
import re
import io

import mammoth
import bleach


_ALLOWED_TAGS = [
    "p", "br", "strong", "em", "u", "span",
    "ul", "ol", "li",
    "h1", "h2", "h3", "h4",
]

_ALLOWED_ATTRS = {
    "span": ["style"],
    "p": ["style"],
    "li": ["style"],
    "h1": ["style"],
    "h2": ["style"],
    "h3": ["style"],
    "h4": ["style"],
}

_ALLOWED_STYLES = ["font-weight", "font-style", "text-decoration"]


@dataclass
class BlockOut:
    order: int
    block_type: str
    text: str
    html: str


def docx_bytes_to_html(docx_bytes: bytes) -> str:
    """
    Mammoth needs a file-like object (supports .read/.seek),
    so wrap bytes in BytesIO.
    """
    with io.BytesIO(docx_bytes) as f:
        result = mammoth.convert_to_html(f)
    return result.value or ""


def sanitize_html(html: str) -> str:
    return bleach.clean(
        html,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRS,
        strip=True,
        strip_comments=True,
    )


def html_to_blocks(html: str) -> List[BlockOut]:
    """
    MVP: Split sanitized HTML into paragraph/list/heading blocks.
    """
    safe = sanitize_html(html).strip()
    if not safe:
        return [BlockOut(order=1, block_type="paragraph", text="", html="")]

    # If doc has no common block tags, keep it as a single block.
    if "<p" not in safe and "<h" not in safe and "<li" not in safe:
        text = bleach.clean(safe, tags=[], strip=True)
        return [BlockOut(order=1, block_type="other", text=text, html=safe)]

    tokens = re.split(r"(</p>|</h1>|</h2>|</h3>|</h4>|</li>)", safe)
    blocks: List[BlockOut] = []
    buf = ""
    order = 1

    for t in tokens:
        if not t:
            continue
        buf += t
        if t in ("</p>", "</h1>", "</h2>", "</h3>", "</h4>", "</li>"):
            chunk = buf.strip()
            buf = ""
            if not chunk:
                continue

            if chunk.startswith("<h"):
                block_type = "heading"
            elif chunk.startswith("<li"):
                block_type = "list_item"
            else:
                block_type = "paragraph"

            text = bleach.clean(chunk, tags=[], strip=True)
            blocks.append(BlockOut(order=order, block_type=block_type, text=text, html=chunk))
            order += 1

    if buf.strip():
        chunk = buf.strip()
        text = bleach.clean(chunk, tags=[], strip=True)
        blocks.append(BlockOut(order=order, block_type="other", text=text, html=chunk))

    return blocks or [BlockOut(order=1, block_type="paragraph", text="", html="")]