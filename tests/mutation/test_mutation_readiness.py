from __future__ import annotations

from context_cascade import lint_bundle


def test_ssot_duplicate_and_budget_boundaries() -> None:
    shared_para = " ".join(f"invariant_{i}" for i in range(45))
    rep = lint_bundle(
        {
            "AGENTS.md": f"# Root\n{shared_para}\n",
            "ccm/standards/a.md": f"# Standard A\n{shared_para}\n",
        },
        l0_budget=20,
    )
    rule_ids = {i.rule_id for i in rep.issues}
    assert "CC001-BUDGET-EXCEEDED" in rule_ids
    assert "CC004-SSOT-DUPLICATE" in rule_ids
