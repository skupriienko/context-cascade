# context-cascade — Architecture

## 1. Architectural Overview

`context-cascade` (`v1.0.1`) is a zero-runtime-dependency linter, KV-cache stability auditor, directive-conflict detector, and progressive-disclosure optimizer for static AI agent instruction repositories (`AGENTS.md`, `CLAUDE.md`, `SKILL.md`, `standards/`). It pairs a deterministic Python 3.10+ control plane (`src/context_cascade/`) with an optional Pure Safe Rust worker (`context-cascade-worker`, `#![forbid(unsafe_code)]`) that computes bit-identical integer token counts and FNV-1a digests via `src/context_cascade/rust_core/fallback.py` parity.

Rather than running lossy LLM summarization or stochastic token dropping, `context-cascade` enforces a 5-layer Cascade Context Mapping (`L0–L4`) budget hierarchy so root routing instructions stay crisp, prefix-cacheable, and contradiction-free.

## 2. Dual-Plane Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                         CONTROL PLANE (Python 3.10+)                        |
|                                                                             |
|  Instruction Bundle (AGENTS.md / SKILL.md / ccm/standards/*.md)             |
|                                     |                                       |
|                                     v                                       |
|  [parser.py]    Markdown Section & Directive AST Extractor                  |
|                 (headings, links, POSITIVE/NEGATIVE polarity, numerics)     |
|                                     |                                       |
|                                     v                                       |
|  [rust_core/]   context-cascade-worker (#![forbid(unsafe_code)])            |
|                 Bit-identical integer token counts + FNV-1a digests         |
|                 (exact parity fallback in rust_core/fallback.py)            |
|                                     |                                       |
|         +---------------------------+---------------------------+           |
|         v                                                       v           |
|  [linter.py]  Rules CC001–CC007                         [optimizer.py]      |
|  - CC001: L0 (2000) .. L4 (12000) token budgets         Splits heavy        |
|  - CC002: Opposing must/never polarities                sections into       |
|  - CC003: Numeric limit mismatches                      ccm/standards/*.md  |
|  - CC004: 4-shingle Jaccard >= 0.65 SSOT dupes          & moves volatile    |
|  - CC005: volatile_head_hits (top 25% KV prefix)        metadata to comment |
|  - CC006: Broken internal pointers                                          |
|  - CC007: Orphan unreferenced files                                         |
|         |                                                       |           |
|         +---------------------------+---------------------------+           |
|                                     v                                       |
|  [models.py]   Typed LintReport & OptimizationPlan Dataclasses              |
|  [cli.py] / [mcp_server.py]  CI exit codes, Mermaid graph & 6-tool MCP      |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/context_cascade/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `models.py` | Typed dataclasses for bundles, findings, and plans | Immutable/serializable JSON output schema |
| `parser.py` | Markdown heading, link, and directive extractor | Captures `POSITIVE`/`NEGATIVE` polarities & numeric limits |
| `linter.py` | Implements `lint_bundle()` rules `CC001–CC007` | Deterministic exit codes and `total_tokens` accounting |
| `optimizer.py` | Implements `optimize_instruction_text()` | Splits bloated `L0` into `ccm/standards/*.md` JIT pointers |
| `rust_core/fallback.py` | Pure-Python parity token counter & FNV-1a hasher | Bit-identical to `context-cascade-worker` |
| `cli.py` | CLI entrypoint (`context-cascade`) | `lint`, `optimize`, `graph` (`--format mermaid`) |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`context-cascade-mcp`) | Exposes 6 tools including `cascade_kv_audit` |

## 4. 5-Layer Cascade Context Mapping (`L0–L4`)

| Layer | Role | Default Budget | KV-Cache Policy |
| :--- | :--- | :---: | :--- |
| `L0` | Root Router (`AGENTS.md` / `CLAUDE.md`) | `<= 2,000` tok | Strictly stable prefix (`CC005` guards top 25%) |
| `L1` | Domain Policies | `<= 3,000` tok | Loaded on domain match |
| `L2` | Skill Definitions (`SKILL.md`) | `<= 6,000` tok | Loaded on skill invocation |
| `L3` | Detailed Standards (`ccm/standards/*.md`) | `<= 4,000` tok | Referenced via JIT pointer from `L0` |
| `L4` | Reference Appendices | `<= 12,000` tok | Loaded only on explicit deep lookup |

## 5. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` (pure Python 3.10+ stdlib).
2. **Bit-Identical Token Parity**: `context-cascade-worker` and `rust_core/fallback.py` produce identical integer token counts and FNV-1a digests across CI and developer machines.
3. **Prefix Cache Stability**: Volatile metadata (`session_id`, `uuid`, timestamps) is flagged by `CC005` inside the top 25% of `L0` and relocated into trailing HTML comments by `optimizer.py`.
4. **Mutation-Tested Core**: `pyproject.toml` configures `mutmut` targeting `linter.py`, `optimizer.py`, and `rust_core/fallback.py`.

## 6. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Volatile token in top 25% of `L0` | Invalidates LLM KV-cache every turn | 7 | 4 | 1 | 28 | `CC005` `volatile_head_hits` check + `optimizer.py` relocation |
| F2 | Conflicting `must` vs `never` directives | Agent oscillates or violates policy | 8 | 3 | 2 | 48 | `CC002` polarity detector + `CC003` numeric limit mismatch |
| F3 | Duplicate rule block drifts across files | Stale guidance injected into prompts | 6 | 3 | 2 | 36 | `CC004` 4-shingle Jaccard (`>= 0.65`) SSOT detector |
| F4 | `optimizer.py` leaves broken JIT pointer | Agent cannot load split standard | 7 | 2 | 1 | 14 | `CC006` broken-link validation + `CC007` orphan detection |
| F5 | Rust worker missing in minimal CI runner | Native binary invocation fails | 3 | 4 | 1 | 12 | Automatic fallback to bit-identical `rust_core/fallback.py` |
| F6 | Oversized MCP stdio request | Memory spike on agent transport | 5 | 2 | 2 | 20 | Bounded JSON-RPC stdio framing in `mcp_server.py` |

## 7. Verification & Quality Gates

- **Test Suite**: `pytest -W error` (with Hypothesis property-based tests and `pytest-cov`)
- **Static Checks**: `ruff check`, `mypy`, `bandit`
- **Mutation Testing**: `mutmut` on `linter.py`, `optimizer.py`, and `rust_core/fallback.py`
- **Related Specifications**: `spec.md`, `docs/spec.md`, `docs/COMPETITIVE_RESEARCH.md`

## 8. CLI & MCP Operational Workflows

- **CI Budget Gate**: Run `context-cascade lint ./my_instructions --budget 2000 --ci` to fail builds when `L0–L4` budgets (`CC001`), conflicting polarities (`CC002`), numeric mismatches (`CC003`), or volatile prefix tokens (`CC005`) appear.
- **Automated Refactoring**: Run `context-cascade optimize AGENTS.md --budget 2000 --out-dir ./cascade_out` to split oversized sections into `ccm/standards/*.md` with verified JIT pointers (`CC006` / `CC007`).
- **Topology Visualization**: Run `context-cascade graph ./cascade_out --format mermaid` to render the `L0–L4` cascade graph for documentation reviews.
- **Stdio MCP Server**: Expose the 6-tool JSON-RPC 2.0 server via `context-cascade-mcp` so coding agents can invoke `cascade_kv_audit` before saving instruction edits.

## 9. Rule Code Reference (`CC001–CC007`)

| Code | Rule Name | Default Threshold / Trigger | Recommended Action |
| :--- | :--- | :--- | :--- |
| `CC001` | Token Budget Exceeded | `L0 > 2000` .. `L4 > 12000` tok | Split heavy sections via `optimize` |
| `CC002` | Opposing Polarity | `POSITIVE` vs `NEGATIVE` on same rule | Reconcile `must` vs `never` |
| `CC003` | Numeric Limit Mismatch | Divergent thresholds across files | Standardize single source of truth |
| `CC004` | SSOT Duplication | 4-shingle Jaccard `>= 0.65` | Deduplicate into shared standard |
| `CC005` | Volatile Prefix Hit | Timestamp / `session_id` / `uuid` in top 25% | Move metadata to trailing comment |
| `CC006` | Broken Internal Link | Missing target Markdown file | Repair or remove JIT pointer |
| `CC007` | Orphan File | Unreferenced file in cascade tree | Link from `L0`/`L1` or archive |

*Verified for `context-cascade` `v1.0.1` (`Apache-2.0`).*
