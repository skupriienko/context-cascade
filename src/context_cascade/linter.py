"""Linter for L0-L4 budgets, directive conflicts, SSOT duplicates, KV-cache stability, and link DAGs."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

from .models import (
    DEFAULT_LAYER_BUDGETS,
    CascadeLayer,
    DirectiveRule,
    LintIssue,
    LintReport,
    ParsedInstructionFile,
)
from .parser import parse_instruction_text


def _shingles(text: str, k: int = 4) -> set[tuple[str, ...]]:
    words = [w.lower() for w in re.findall(r"[A-Za-z0-9_]+", text)]
    if len(words) < k:
        return set()
    return {tuple(words[i : i + k]) for i in range(len(words) - k + 1)}


def _detect_conflicts(files: list[ParsedInstructionFile]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    by_subject: dict[str, list[DirectiveRule]] = {}
    for pf in files:
        for d in pf.directives:
            by_subject.setdefault(d.subject_key, []).append(d)

    for subject, rules in by_subject.items():
        pols = {r.polarity for r in rules}
        if "POSITIVE" in pols and "NEGATIVE" in pols:
            locs = ", ".join(f"{r.file_path}#{r.section_title}" for r in rules[:4])
            issues.append(
                LintIssue(
                    rule_id="CC002-DIRECTIVE-CONFLICT",
                    severity="error",
                    file_path=rules[0].file_path,
                    message=f"Conflicting POSITIVE vs NEGATIVE directives on '{subject}' ({locs}).",
                )
            )
        limits = {r.numeric_limit for r in rules if r.numeric_limit is not None}
        if len(limits) > 1:
            issues.append(
                LintIssue(
                    rule_id="CC003-LIMIT-MISMATCH",
                    severity="warning",
                    file_path=rules[0].file_path,
                    message=f"Conflicting numeric limits {sorted(limits)} on '{subject}'.",
                )
            )
    return issues


def _detect_duplicates(files: list[ParsedInstructionFile]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    indexed: list[tuple[str, str, set[tuple[str, ...]]]] = []
    for pf in files:
        for sec in pf.sections:
            if sec.tokens < 40:
                continue
            sh = _shingles(sec.body)
            if len(sh) >= 6:
                indexed.append((pf.path, sec.title, sh))

    seen_pairs: set[tuple[str, str]] = set()
    for i in range(len(indexed)):
        p1, t1, s1 = indexed[i]
        for j in range(i + 1, len(indexed)):
            p2, t2, s2 = indexed[j]
            if p1 == p2:
                continue
            union = len(s1 | s2)
            if union == 0:
                continue
            jacc = len(s1 & s2) / union
            if jacc >= 0.65:
                key = (min(p1, p2), max(p1, p2))
                if key not in seen_pairs:
                    seen_pairs.add(key)
                    issues.append(
                        LintIssue(
                            rule_id="CC004-SSOT-DUPLICATE",
                            severity="warning",
                            file_path=p1,
                            message=f"Section '{t1}' duplicates '{t2}' in {p2} (Jaccard={jacc:.2f}); extract to SSOT.",
                        )
                    )
    return issues


def lint_bundle(
    files: Mapping[str, str],
    *,
    l0_budget: int = 2000,
    target: str = "bundle://cascade",
) -> LintReport:
    """Lint an in-memory mapping of relative paths to Markdown instruction contents."""
    budgets = dict(DEFAULT_LAYER_BUDGETS)
    budgets[CascadeLayer.L0] = l0_budget

    parsed_files = [
        parse_instruction_text(path.replace("\\", "/"), content)
        for path, content in sorted(files.items())
    ]
    issues: list[LintIssue] = []
    norm_paths = {pf.path for pf in parsed_files}
    inbound_refs: set[str] = set()
    adj: dict[str, list[str]] = {pf.path: [] for pf in parsed_files}

    for pf in parsed_files:
        max_tok = budgets[pf.layer]
        if pf.tokens > max_tok:
            issues.append(
                LintIssue(
                    rule_id="CC001-BUDGET-EXCEEDED",
                    severity="error",
                    file_path=pf.path,
                    message=f"{pf.layer.value} file uses {pf.tokens} tokens (budget {max_tok}).",
                )
            )
        if pf.layer == CascadeLayer.L0 and pf.volatile_head_hits > 0:
            issues.append(
                LintIssue(
                    rule_id="CC005-KV-VOLATILE-HEAD",
                    severity="warning",
                    file_path=pf.path,
                    message=(
                        f"Found {pf.volatile_head_hits} volatile timestamp/UUID marker(s) in top 25% "
                        "of L0 file (breaks KV-cache prefix stability)."
                    ),
                )
            )
        base_dir = Path(pf.path).parent
        for link in pf.links:
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (base_dir / link).as_posix()
            while resolved.startswith("./"):
                resolved = resolved[2:]
            if resolved not in norm_paths:
                issues.append(
                    LintIssue(
                        rule_id="CC006-BROKEN-LINK",
                        severity="error",
                        file_path=pf.path,
                        message=f"Broken relative JIT link: {link!r} -> {resolved!r}.",
                    )
                )
            else:
                inbound_refs.add(resolved)
                adj[pf.path].append(resolved)

    if len(parsed_files) > 1:
        for pf in parsed_files:
            if pf.layer != CascadeLayer.L0 and pf.path not in inbound_refs:
                issues.append(
                    LintIssue(
                        rule_id="CC007-ORPHAN-FILE",
                        severity="warning",
                        file_path=pf.path,
                        message=f"{pf.layer.value} file is unreachable from L0/L1/L2 links.",
                    )
                )

    issues.extend(_detect_conflicts(parsed_files))
    issues.extend(_detect_duplicates(parsed_files))

    passed = not any(i.severity == "error" for i in issues)
    total_tokens = sum(pf.tokens for pf in parsed_files)
    return LintReport(
        target=target,
        passed=passed,
        total_tokens=total_tokens,
        file_count=len(parsed_files),
        issues=tuple(issues),
        files=tuple(parsed_files),
    )


def lint_directory(root: Path, *, l0_budget: int = 2000) -> LintReport:
    """Lint all Markdown instruction files under a directory."""
    base = Path(root)
    if not base.is_dir():
        raise FileNotFoundError(f"Directory not found: {base}")
    files: dict[str, str] = {}
    for md in sorted(base.rglob("*.md")):
        rel = md.relative_to(base).as_posix()
        files[rel] = md.read_text(encoding="utf-8", errors="ignore")
    return lint_bundle(files, l0_budget=l0_budget, target=str(base))
