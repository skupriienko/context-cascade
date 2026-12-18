from __future__ import annotations

from pathlib import Path

from context_cascade import (
    CascadeLayer,
    analyze_text_py,
    classify_layer,
    lint_bundle,
    lint_directory,
    optimize_instruction_text,
)


def test_layer_classification() -> None:
    assert classify_layer("AGENTS.md") == CascadeLayer.L0
    assert classify_layer("domains/vue/ccm/README.md") == CascadeLayer.L1
    assert classify_layer("skills/foo/SKILL.md") == CascadeLayer.L2
    assert classify_layer("ccm/standards/rules.md") == CascadeLayer.L3
    assert classify_layer("appendices/ref.md") == CascadeLayer.L4


def test_optimize_bloated_agents_md_and_lint_passes(tmp_path: Path) -> None:
    sections = []
    for i in range(15):
        sections.append(
            f"## Heavy Section {i}\nYou must always follow invariant {i}.\n" + ("token " * 180)
        )
    raw = "generated_at: 2026-12-09\n# Root Router\n\n" + "\n\n".join(sections)
    assert analyze_text_py(raw).estimated_tokens > 3000

    plan = optimize_instruction_text(raw, budget=2000, out_dir=tmp_path)
    assert plan.optimized_l0_tokens <= 2000
    assert len(plan.extracted_files) >= 5

    rep = lint_directory(tmp_path, l0_budget=2000)
    assert rep.passed is True
    assert not any(i.rule_id == "CC005-KV-VOLATILE-HEAD" for i in rep.issues)


def test_conflict_broken_link_and_kv_volatile_detection() -> None:
    rep = lint_bundle(
        {
            "AGENTS.md": (
                "timestamp: 2026-12-09\n# Root\n"
                "Agents MUST always validate schemas before deploy.\n"
                "[Missing](ccm/standards/missing.md)\n"
            ),
            "ccm/standards/conflict.md": (
                "# Conflict\nAgents MUST NOT validate schemas before deploy.\n"
            ),
        }
    )
    rule_ids = {i.rule_id for i in rep.issues}
    assert "CC002-DIRECTIVE-CONFLICT" in rule_ids
    assert "CC005-KV-VOLATILE-HEAD" in rule_ids
    assert "CC006-BROKEN-LINK" in rule_ids
    assert "CC007-ORPHAN-FILE" in rule_ids
    assert rep.passed is False
