"""6-tool zero-dependency Stdio JSON-RPC 2.0 MCP server for context-cascade."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .linter import lint_bundle, lint_directory
from .optimizer import build_cascade_mermaid, optimize_instruction_text
from .rust_core import analyze_text

MAX_MCP_CHARS = 8000

MCP_TOOLS: tuple[dict[str, Any], ...] = (
    {
        "name": "cascade_lint",
        "description": "Lint an instruction directory or file bundle for budgets, conflicts, duplicates, and broken links.",
    },
    {
        "name": "cascade_optimize",
        "description": "Refactor a bloated instruction file into a budgeted L0 router + L3 JIT files.",
    },
    {
        "name": "cascade_conflicts",
        "description": "Extract normative directive conflicts across instruction files.",
    },
    {
        "name": "cascade_graph",
        "description": "Generate Mermaid link graph across L0-L4 instruction files.",
    },
    {
        "name": "cascade_kv_audit",
        "description": "Audit L0 instruction text for KV-cache prefix volatility markers.",
    },
    {
        "name": "cascade_budget",
        "description": "Compute exact Rust/Python token and structural metrics for text.",
    },
)


def _bound_output(payload: Any) -> str:
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if len(text) <= MAX_MCP_CHARS:
        return text
    return text[: MAX_MCP_CHARS - 20] + "\n... [TRUNCATED]"


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Dispatch one MCP tool call deterministically."""
    if name == "cascade_lint":
        l0_budget = int(arguments.get("budget", 2000))
        if "files" in arguments and isinstance(arguments["files"], dict):
            return lint_bundle(arguments["files"], l0_budget=l0_budget).to_dict()
        return lint_directory(Path(str(arguments.get("path", "."))), l0_budget=l0_budget).to_dict()

    if name == "cascade_optimize":
        raw = str(arguments.get("text", ""))
        if not raw and "path" in arguments:
            raw = Path(str(arguments["path"])).read_text(encoding="utf-8")
        budget = int(arguments.get("budget", 2000))
        out_dir = Path(str(arguments["out_dir"])) if arguments.get("out_dir") else None
        return optimize_instruction_text(raw, budget=budget, out_dir=out_dir).to_dict()

    if name == "cascade_conflicts":
        files = dict(arguments.get("files", {}))
        rep = lint_bundle(files)
        conflicts = [
            i.to_dict()
            for i in rep.issues
            if i.rule_id in {"CC002-DIRECTIVE-CONFLICT", "CC003-LIMIT-MISMATCH"}
        ]
        return {"conflict_count": len(conflicts), "conflicts": conflicts}

    if name == "cascade_graph":
        rep = lint_directory(Path(str(arguments.get("path", "."))))
        edges: list[tuple[str, str]] = []
        for f in rep.files:
            base = Path(f.path).parent
            for link in f.links:
                if not link.startswith(("http://", "https://")):
                    edges.append((f.path, (base / link).as_posix().lstrip("./")))
        return {"mermaid": build_cascade_mermaid([f.path for f in rep.files], edges)}

    if name == "cascade_kv_audit":
        raw = str(arguments.get("text", ""))
        m = analyze_text(raw)
        return {
            "volatile_head_hits": m.volatile_head_hits,
            "stable_prefix": m.volatile_head_hits == 0,
            "estimated_tokens": m.estimated_tokens,
        }

    if name == "cascade_budget":
        raw = str(arguments.get("text", ""))
        m = analyze_text(raw)
        return {
            "fnv64_hex": m.fnv64_hex,
            "estimated_tokens": m.estimated_tokens,
            "code_block_tokens": m.code_block_tokens,
            "heading_count": m.heading_count,
            "link_count": m.link_count,
            "volatile_head_hits": m.volatile_head_hits,
            "norm_shingle_hash": m.norm_shingle_hash,
        }

    raise ValueError(f"Unknown tool: {name!r}")


def handle_jsonrpc_request(req: dict[str, Any]) -> dict[str, Any]:
    """Handle a single JSON-RPC 2.0 MCP request."""
    req_id = req.get("id")
    method = str(req.get("method", ""))
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "context-cascade", "version": "1.0.1"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": t["name"],
                        "description": t["description"],
                        "inputSchema": {"type": "object", "properties": {}},
                    }
                    for t in MCP_TOOLS
                ]
            },
        }
    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        args = params.get("arguments") or {}
        try:
            res = call_tool(tool_name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": _bound_output(res)}]},
            }
        except (ValueError, KeyError, TypeError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    """Run Stdio JSON-RPC 2.0 MCP server loop."""
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            req = json.loads(text)
            resp = handle_jsonrpc_request(req)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
