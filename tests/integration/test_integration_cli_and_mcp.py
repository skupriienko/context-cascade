from __future__ import annotations

import json
from pathlib import Path

from context_cascade.cli import main as cli_main
from context_cascade.mcp_server import MCP_TOOLS, handle_jsonrpc_request
from context_cascade.rust_core import analyze_text, analyze_text_py


def test_rust_worker_parity_when_built() -> None:
    samples = [
        "",
        "generated_at: 2026-12-09\n# Title\n[Doc](a.md)\n```py\nx=1\n```",
        "Привіт світ! Це тест юнікоду — і токенів.",
    ]
    for s in samples:
        assert analyze_text(s, use_rust=True) == analyze_text_py(s)


def test_cli_optimize_lint_and_graph(tmp_path: Path, capsys) -> None:
    src = tmp_path / "AGENTS.md"
    src.write_text("# Root\n\n" + ("## Sec\nword " * 800), encoding="utf-8")
    out_dir = tmp_path / "out"

    rc_opt = cli_main(["optimize", str(src), "--budget", "2000", "--out-dir", str(out_dir)])
    assert rc_opt == 0
    opt_data = json.loads(capsys.readouterr().out)
    assert opt_data["optimized_l0_tokens"] <= 2000

    rc_lint = cli_main(["lint", str(out_dir), "--budget", "2000", "--ci"])
    assert rc_lint == 0
    capsys.readouterr()

    rc_graph = cli_main(["graph", str(out_dir), "--format", "mermaid"])
    assert rc_graph == 0
    assert "flowchart LR" in capsys.readouterr().out


def test_mcp_initialize_list_and_call() -> None:
    init = handle_jsonrpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init["result"]["serverInfo"]["name"] == "context-cascade"

    listed = handle_jsonrpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(listed["result"]["tools"]) == len(MCP_TOOLS) == 6

    res = handle_jsonrpc_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "cascade_kv_audit",
                "arguments": {"text": "generated_at: 2026-12-09\n# A"},
            },
        }
    )
    payload = json.loads(res["result"]["content"][0]["text"])
    assert payload["volatile_head_hits"] == 1
    assert payload["stable_prefix"] is False
