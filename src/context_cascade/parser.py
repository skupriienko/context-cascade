"""Layer classifier, Markdown section parser, and normative directive AST extractor."""

from __future__ import annotations

import re
from pathlib import Path

from .models import CascadeLayer, DirectiveRule, ParsedInstructionFile, SectionNode
from .rust_core import analyze_text

_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FRONTMATTER_LAYER_RE = re.compile(r"^ccm_layer:\s*([A-Za-z0-9_-]+)", re.MULTILINE)
_NEG_RE = re.compile(r"\b(must\s+not|never|do\s+not|forbid|prohibit|cannot)\b", re.IGNORECASE)
_POS_RE = re.compile(r"\b(must|always|require|enforce)\b", re.IGNORECASE)
_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")
_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "to",
        "of",
        "in",
        "on",
        "for",
        "with",
        "and",
        "or",
        "is",
        "be",
        "must",
        "not",
        "never",
        "always",
        "do",
        "forbid",
        "prohibit",
        "require",
        "enforce",
        "cannot",
        "all",
        "any",
        "use",
    }
)


def classify_layer(rel_path: str, raw: str = "") -> CascadeLayer:
    """Classify an instruction file into L0..L4 using path and frontmatter."""
    m = _FRONTMATTER_LAYER_RE.search(raw[:1000])
    if m:
        val = m.group(1).strip().lower()
        if val in {"l0", "root", "root-router"}:
            return CascadeLayer.L0
        if val in {"l1", "domain", "domain-router"}:
            return CascadeLayer.L1
        if val in {"l2", "skill"}:
            return CascadeLayer.L2
        if val in {"l3", "standard", "standards", "rule", "rules"}:
            return CascadeLayer.L3
        if val in {"l4", "reference", "references", "appendix", "appendices"}:
            return CascadeLayer.L4

    norm = rel_path.replace("\\", "/").lower()
    name = Path(norm).name
    if name in {"agents.md", "claude.md", "gemini.md", ".cursorrules", "copilot-instructions.md"}:
        return CascadeLayer.L0
    if "ccm/readme.md" in norm or name == "catalog.yaml":
        return CascadeLayer.L1
    if name == "skill.md":
        return CascadeLayer.L2
    parts = set(Path(norm).parts)
    if "standards" in parts or "rules" in parts:
        return CascadeLayer.L3
    if "references" in parts or "appendices" in parts:
        return CascadeLayer.L4
    return CascadeLayer.L3


def extract_directives(file_path: str, section_title: str, body: str) -> tuple[DirectiveRule, ...]:
    """Extract normative POSITIVE/NEGATIVE directives and numeric limits."""
    rules: list[DirectiveRule] = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        polarity = ""
        if _NEG_RE.search(stripped):
            polarity = "NEGATIVE"
        elif _POS_RE.search(stripped):
            polarity = "POSITIVE"
        if not polarity:
            continue
        tokens = [
            tok.lower()
            for tok in re.findall(r"[A-Za-z0-9_]+", stripped)
            if tok.lower() not in _STOPWORDS and not tok.isdigit()
        ]
        if len(tokens) < 2:
            continue
        subject_key = " ".join(tokens[:4])
        num_m = _NUM_RE.search(stripped)
        num_val = float(num_m.group(1)) if num_m else None
        rules.append(
            DirectiveRule(
                file_path=file_path,
                section_title=section_title,
                polarity=polarity,
                subject_key=subject_key,
                numeric_limit=num_val,
                raw_line=stripped,
            )
        )
    return tuple(rules)


def parse_instruction_text(rel_path: str, raw: str) -> ParsedInstructionFile:
    """Parse a single instruction Markdown file into layer, sections, links, and directives."""
    layer = classify_layer(rel_path, raw)
    metrics = analyze_text(raw)

    sections_acc: list[tuple[str, int, list[str]]] = []
    cur_title = "Preamble"
    cur_level = 0
    cur_lines: list[str] = []

    for line in raw.splitlines():
        hm = _HEADING_RE.match(line)
        if hm:
            if cur_lines:
                sections_acc.append((cur_title, cur_level, cur_lines))
            cur_level = len(hm.group(1))
            cur_title = hm.group(2).strip()
            cur_lines = [line]
        else:
            cur_lines.append(line)
    if cur_lines or not sections_acc:
        sections_acc.append((cur_title, cur_level, cur_lines))

    sections: list[SectionNode] = []
    all_links: list[str] = []
    all_directives: list[DirectiveRule] = []

    for title, lvl, lines in sections_acc:
        body = "\n".join(lines).strip()
        sec_tokens = analyze_text(body).estimated_tokens if body else 0
        sec_links = tuple(_LINK_RE.findall(body))
        sec_dirs = extract_directives(rel_path, title, body)
        all_links.extend(sec_links)
        all_directives.extend(sec_dirs)
        sections.append(
            SectionNode(
                title=title,
                level=lvl,
                body=body,
                tokens=sec_tokens,
                links=sec_links,
                directives=sec_dirs,
            )
        )

    return ParsedInstructionFile(
        path=rel_path,
        layer=layer,
        tokens=metrics.estimated_tokens,
        volatile_head_hits=metrics.volatile_head_hits,
        links=tuple(dict.fromkeys(all_links)),
        sections=tuple(sections),
        directives=tuple(all_directives),
    )
