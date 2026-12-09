"""Rust-accelerated text metrics with exact 1:1 Python fallback."""

from __future__ import annotations

from .fallback import TextMetrics, analyze_text_py, fnv1a_64_hex
from .worker import call_worker, find_worker_binary


def analyze_text(raw: str, *, use_rust: bool = True) -> TextMetrics:
    """Analyze text using Pure Safe Rust worker when available, else Python fallback."""
    if use_rust:
        rust_res = call_worker(raw)
        if rust_res is not None:
            return rust_res
    return analyze_text_py(raw)


__all__ = [
    "TextMetrics",
    "analyze_text",
    "analyze_text_py",
    "call_worker",
    "find_worker_binary",
    "fnv1a_64_hex",
]
