"""Command-line interface for context-cascade."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import mcp_server
from .linter import lint_directory
from .optimizer import build_cascade_mermaid, optimize_instruction_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context-cascade", description="5-layer CCM instruction linter and optimizer."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    lint_p = sub.add_parser("lint", help="Lint an instruction directory.")
    lint_p.add_argument("target", help="Directory containing AGENTS.md / CCM files.")
    lint_p.add_argument("--budget", type=int, default=2000, help="L0 token budget.")
    lint_p.add_argument("--ci", action="store_true", help="Exit 1 if any error issue is found.")

    opt_p = sub.add_parser(
        "optimize", help="Split a bloated instruction file into L0 + L3 JIT files."
    )
    opt_p.add_argument("target", help="Path to AGENTS.md / CLAUDE.md.")
    opt_p.add_argument("--budget", type=int, default=2000, help="Target L0 token budget.")
    opt_p.add_argument(
        "--out-dir", default="", help="Optional output directory to write split files."
    )

    graph_p = sub.add_parser("graph", help="Emit L0-L4 link graph.")
    graph_p.add_argument("target", help="Instruction directory.")
    graph_p.add_argument("--format", choices=("mermaid", "json"), default="mermaid")

    sub.add_parser("mcp", help="Run the 6-tool Stdio JSON-RPC 2.0 MCP server.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "mcp":
        return mcp_server.main()

    if args.command == "lint":
        rep = lint_directory(Path(args.target), l0_budget=int(args.budget))
        sys.stdout.write(json.dumps(rep.to_dict(), indent=2) + "\n")
        if args.ci and not rep.passed:
            return 1
        return 0

    if args.command == "optimize":
        src = Path(args.target)
        raw = src.read_text(encoding="utf-8")
        out_dir = Path(args.out_dir) if args.out_dir else None
        plan = optimize_instruction_text(
            raw, budget=int(args.budget), out_dir=out_dir, l0_filename=src.name
        )
        sys.stdout.write(json.dumps(plan.to_dict(), indent=2) + "\n")
        return 0

    rep = lint_directory(Path(args.target))
    edges: list[tuple[str, str]] = []
    for f in rep.files:
        base = Path(f.path).parent
        for link in f.links:
            if not link.startswith(("http://", "https://")):
                edges.append((f.path, (base / link).as_posix().lstrip("./")))
    if args.format == "mermaid":
        sys.stdout.write(build_cascade_mermaid([f.path for f in rep.files], edges))
    else:
        sys.stdout.write(
            json.dumps({"files": [f.path for f in rep.files], "edges": edges}, indent=2) + "\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
