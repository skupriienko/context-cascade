from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from context_cascade import analyze_text, analyze_text_py


@given(st.text(max_size=600))
def test_rust_and_python_metrics_always_match(raw: str) -> None:
    assert analyze_text(raw, use_rust=True) == analyze_text_py(raw)
