"""Progressive-disclosure L0 -> L3 splitter and KV-cache head stabilizer."""

from __future__ import annotations

import re
from pathlib import Path

from .models import OptimizePlan, SplitArtifact
from .parser import parse_instruction_text
from .rust_core import analyze_text

_SLUG_RE = re.compile(r"[^a-z0-9]+")
_VOLATILE_LINE_RE = re.compile(
    r"(?:generated_at|timestamp|session_id|uuid|last_updated|\b20\d{2}-\d{2}-\d{2}\b)",
    re.IGNORECASE,
)


def _slugify(title: str) -> str:
    slug = _SLUG_RE.sub("_", title.lower()).strip("_")
    return slug or "section"


def _one_line_summary(body: str) -> str:
    for line in body.splitlines():
        s = line.strip()
        if s and not s.startswith("#") and not s.startswith("```"):
            return (s[:80] + "...") if len(s) > 80 else s
    return "Deferred progressive-disclosure reference."


def optimize_instruction_text(
    raw: str,
    *,
    budget: int = 2000,
    out_dir: Path | None = None,
    l0_filename: str = "AGENTS.md",
) -> OptimizePlan:
    """Refactor a flat instruction file into a budgeted L0 router + L3 JIT standards."""
    parsed = parse_instruction_text(l0_filename, raw)
    original_tokens = parsed.tokens

    if original_tokens <= budget and parsed.volatile_head_hits == 0:
        if out_dir is not None:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            (Path(out_dir) / l0_filename).write_text(raw, encoding="utf-8")
        return OptimizePlan(
            original_tokens=original_tokens,
            optimized_l0_tokens=original_tokens,
            budget=budget,
            l0_content=raw,
            extracted_files=(),
        )

    kept_blocks: list[str] = []
    jit_pointers: list[str] = []
    extracted: list[SplitArtifact] = []
    deferred_meta: list[str] = []

    # Stabilize KV-cache head by moving volatile metadata lines out of top sections
    sections = list(parsed.sections)
    # Keep first heading/preamble and extract heaviest sections until L0 <= budget
    ranked_indices = sorted(
        range(1, len(sections)),
        key=lambda idx: sections[idx].tokens,
        reverse=True,
    )

    to_extract: set[int] = set()
    current_est = original_tokens
    for idx in ranked_indices:
        if current_est <= int(budget * 0.85) and sections[idx].tokens < 180:
            break
        to_extract.add(idx)
        current_est -= max(0, sections[idx].tokens - 25)

    used_slugs: set[str] = set()
    for idx, sec in enumerate(sections):
        if idx in to_extract:
            base_slug = _slugify(sec.title)
            slug = base_slug
            counter = 2
            while slug in used_slugs:
                slug = f"{base_slug}_{counter}"
                counter += 1
            used_slugs.add(slug)
            rel_path = f"ccm/standards/{slug}.md"
            extracted.append(
                SplitArtifact(
                    rel_path=rel_path,
                    title=sec.title,
                    tokens=sec.tokens,
                    content=sec.body + "\n",
                )
            )
            jit_pointers.append(f"- [{sec.title}]({rel_path}) — {_one_line_summary(sec.body)}")
        else:
            clean_lines: list[str] = []
            for line in sec.body.splitlines():
                if _VOLATILE_LINE_RE.search(line):
                    deferred_meta.append(line)
                else:
                    clean_lines.append(line)
            cleaned = "\n".join(clean_lines).strip()
            if cleaned:
                kept_blocks.append(cleaned)

    if jit_pointers:
        kept_blocks.append("## JIT Standards (L3)\n\n" + "\n".join(jit_pointers))
    if deferred_meta:
        kept_blocks.append("<!-- Metadata: " + " | ".join(deferred_meta) + " -->")

    l0_content = "\n\n".join(kept_blocks).strip() + "\n"
    opt_tokens = analyze_text(l0_content).estimated_tokens

    if out_dir is not None:
        root = Path(out_dir)
        root.mkdir(parents=True, exist_ok=True)
        (root / l0_filename).write_text(l0_content, encoding="utf-8")
        for art in extracted:
            target = root / art.rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(art.content, encoding="utf-8")

    return OptimizePlan(
        original_tokens=original_tokens,
        optimized_l0_tokens=opt_tokens,
        budget=budget,
        l0_content=l0_content,
        extracted_files=tuple(extracted),
    )


def build_cascade_mermaid(files: list[str], edges: list[tuple[str, str]]) -> str:
    """Render a Mermaid flowchart of L0 -> L4 instruction links."""
    lines = ["flowchart LR"]
    node_ids = {p: f"N{idx}" for idx, p in enumerate(sorted(set(files)))}
    for p, nid in node_ids.items():
        lines.append(f'    {nid}["{p}"]')
    for src, dst in edges:
        if src in node_ids and dst in node_ids:
            lines.append(f"    {node_ids[src]} --> {node_ids[dst]}")
    return "\n".join(lines) + "\n"
