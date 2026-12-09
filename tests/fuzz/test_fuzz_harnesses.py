from __future__ import annotations

import pytest

from context_cascade import analyze_text, lint_bundle


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "\x00\xff\xfe",
        "```\nunclosed fence",
        "[](" * 100,
        "# " * 200,
    ],
)
def test_fuzz_malformed_markdown_never_crashes(payload: str) -> None:
    m = analyze_text(payload)
    assert len(m.fnv64_hex) == 16
    rep = lint_bundle({"AGENTS.md": payload})
    assert rep.file_count == 1
