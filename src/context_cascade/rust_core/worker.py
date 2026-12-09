"""Persistent subprocess bridge to the Pure Safe Rust context-cascade-worker."""

from __future__ import annotations

import atexit
import subprocess  # nosec B404
import threading
from pathlib import Path

from .fallback import TextMetrics

_BIN_NAME = "context-cascade-worker"
_LOCK = threading.Lock()
_PROC: subprocess.Popen[str] | None = None


def find_worker_binary() -> Path | None:
    """Locate the release context-cascade-worker binary if built."""
    repo_root = Path(__file__).resolve().parents[3]
    candidate = repo_root / "rust" / "target" / "release" / _BIN_NAME
    return candidate if candidate.is_file() else None


def _stop_worker() -> None:
    global _PROC
    if _PROC is not None and _PROC.poll() is None:
        _PROC.terminate()
        try:
            _PROC.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _PROC.kill()
    _PROC = None


atexit.register(_stop_worker)


def call_worker(raw: str) -> TextMetrics | None:
    """Send hex-encoded UTF-8 text to the persistent Rust worker."""
    binary = find_worker_binary()
    if binary is None:
        return None
    hex_payload = raw.encode("utf-8").hex()

    global _PROC
    with _LOCK:
        if _PROC is None or _PROC.poll() is not None:
            _PROC = subprocess.Popen(  # nosec B603
                [str(binary), "--worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
            )
        if _PROC.stdin is None or _PROC.stdout is None:
            return None
        try:
            _PROC.stdin.write(hex_payload + "\n")
            _PROC.stdin.flush()
            reply = _PROC.stdout.readline().strip()
        except OSError:
            _stop_worker()
            return None

    parts = reply.split("\t")
    if len(parts) != 7 or len(parts[0]) != 16:
        return None
    try:
        return TextMetrics(
            fnv64_hex=parts[0],
            estimated_tokens=int(parts[1]),
            code_block_tokens=int(parts[2]),
            heading_count=int(parts[3]),
            link_count=int(parts[4]),
            volatile_head_hits=int(parts[5]),
            norm_shingle_hash=parts[6],
        )
    except ValueError:
        return None
