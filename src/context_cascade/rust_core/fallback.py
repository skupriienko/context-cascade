"""Pure-Python 1:1 fallback matching context-cascade-worker metrics."""

from __future__ import annotations

import string
from dataclasses import dataclass

_ASCII_PUNCT = frozenset(string.punctuation)
_VOLATILE_MARKERS = ("generated_at", "timestamp", "session_id", "uuid", "last_updated")


@dataclass(frozen=True)
class TextMetrics:
    fnv64_hex: str
    estimated_tokens: int
    code_block_tokens: int
    heading_count: int
    link_count: int
    volatile_head_hits: int
    norm_shingle_hash: str


def fnv1a_64_hex(data: bytes) -> str:
    """Compute deterministic 64-bit FNV-1a hex digest."""
    h = 0xCBF29CE484222325
    mask = 0xFFFFFFFFFFFFFFFF
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) & mask
    return f"{h:016x}"


def _estimate_tokens_formula(raw: str) -> int:
    if not raw:
        return 0
    utf8_bytes = len(raw.encode("utf-8"))
    punct_count = 0
    newline_count = 0
    for ch in raw:
        if ch == "\n":
            newline_count += 1
        elif ch in _ASCII_PUNCT:
            punct_count += 1
    return (utf8_bytes + 3) // 4 + punct_count // 2 + newline_count // 2


def _has_volatile_marker(line_lower: str) -> bool:
    if any(m in line_lower for m in _VOLATILE_MARKERS):
        return True
    n = len(line_lower)
    if n >= 10:
        for i in range(n - 9):
            if (
                line_lower[i].isascii()
                and line_lower[i].isdigit()
                and line_lower[i + 1].isascii()
                and line_lower[i + 1].isdigit()
                and line_lower[i + 2].isascii()
                and line_lower[i + 2].isdigit()
                and line_lower[i + 3].isascii()
                and line_lower[i + 3].isdigit()
                and line_lower[i + 4] == "-"
                and line_lower[i + 5].isascii()
                and line_lower[i + 5].isdigit()
                and line_lower[i + 6].isascii()
                and line_lower[i + 6].isdigit()
                and line_lower[i + 7] == "-"
                and line_lower[i + 8].isascii()
                and line_lower[i + 8].isdigit()
                and line_lower[i + 9].isascii()
                and line_lower[i + 9].isdigit()
            ):
                return True
    return False


def analyze_text_py(raw: str) -> TextMetrics:
    """Analyze Markdown instruction text with exact 1:1 parity to context-cascade-worker."""
    raw_bytes = raw.encode("utf-8")
    estimated_tokens = _estimate_tokens_formula(raw)
    lines = raw.splitlines()
    total_lines = len(lines)
    head_cutoff = 0 if total_lines == 0 else (total_lines + 3) // 4

    heading_count = 0
    link_count = 0
    volatile_head_hits = 0
    in_fence = False
    code_lines: list[str] = []

    for idx, line in enumerate(lines):
        t = line.lstrip()
        if t.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            code_lines.append(line + "\n")
        elif t.startswith(("# ", "## ", "### ")):
            heading_count += 1
        link_count += line.count("](")
        if idx < head_cutoff and _has_volatile_marker(line.lower()):
            volatile_head_hits += 1

    code_block_tokens = _estimate_tokens_formula("".join(code_lines))

    norm_tokens: list[str] = []
    cur: list[str] = []
    for ch in raw:
        if ch.isascii() and ch.isalnum():
            cur.append(ch.lower())
        elif cur:
            norm_tokens.append("".join(cur))
            cur.clear()
    if cur:
        norm_tokens.append("".join(cur))
    norm_joined = " ".join(norm_tokens)

    return TextMetrics(
        fnv64_hex=fnv1a_64_hex(raw_bytes),
        estimated_tokens=estimated_tokens,
        code_block_tokens=code_block_tokens,
        heading_count=heading_count,
        link_count=link_count,
        volatile_head_hits=volatile_head_hits,
        norm_shingle_hash=fnv1a_64_hex(norm_joined.encode("utf-8")),
    )
