"""Detect directive conflicts and KV-cache volatile heads across instruction files."""

from context_cascade import lint_bundle


def main() -> None:
    rep = lint_bundle(
        {
            "AGENTS.md": "generated_at: 2026-12-09\n# Root\nYou MUST run pytest before commit.\n",
            "ccm/standards/testing.md": "# Testing\nYou MUST NOT run pytest in hooks.\n",
        }
    )
    for issue in rep.issues:
        print(f"[{issue.severity}] {issue.rule_id}: {issue.message}")


if __name__ == "__main__":
    main()
