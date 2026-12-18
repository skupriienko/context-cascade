"""Verify Rust worker vs Python fallback parity and timing."""

import time

from context_cascade import analyze_text, analyze_text_py


def main() -> None:
    sample = (
        "generated_at: 2026-12-09\n# Header\n[Standard](ccm/standards/a.md)\n```py\nx = 1\n```\n"
        * 40
    )
    t0 = time.perf_counter()
    py_res = analyze_text_py(sample)
    t1 = time.perf_counter()
    rs_res = analyze_text(sample, use_rust=True)
    t2 = time.perf_counter()
    if py_res != rs_res:
        raise RuntimeError(f"Parity mismatch: {py_res} != {rs_res}")
    print(
        f"Parity OK tokens={rs_res.estimated_tokens} py={(t1 - t0) * 1000:.2f}ms rust={(t2 - t1) * 1000:.2f}ms"
    )


if __name__ == "__main__":
    main()
