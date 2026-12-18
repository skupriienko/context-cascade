"""Quickstart: split a bloated AGENTS.md into a budgeted L0 router + L3 JIT files."""

import tempfile
from pathlib import Path

from context_cascade import lint_directory, optimize_instruction_text


def main() -> None:
    heavy = (
        "## Rule Block {i}\nYou must always verify tests before shipping.\n"
        + ("word " * 180)
        + "\n"
    )
    raw = "# AGENTS\n\n" + "".join(heavy.format(i=i) for i in range(12))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        plan = optimize_instruction_text(raw, budget=2000, out_dir=out)
        rep = lint_directory(out, l0_budget=2000)
        print(
            f"Tokens: {plan.original_tokens} -> {plan.optimized_l0_tokens} | "
            f"extracted={len(plan.extracted_files)} | lint_passed={rep.passed}"
        )


if __name__ == "__main__":
    main()
