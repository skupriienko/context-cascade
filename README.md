# context-cascade

**`context-cascade`** is a deterministic, zero-runtime-dependency Python 3.10+ package with reader-first documentation, strict verification contracts, and Pure Safe Rust (`#![forbid(unsafe_code)]`) acceleration where applicable.

## The Problem

Flat 50 KB `AGENTS.md` and `CLAUDE.md` files degrade agent reasoning through attention dilution, KV-cache invalidation, and conflicting directives. `context-cascade` lints 5-layer Cascade Context Mapping (`L0–L4`) budgets, flags directive conflicts, and refactors bloated files into JIT cascades with a Pure Safe Rust core.

See [spec.md](spec.md) (mirrored at [docs/spec.md](docs/spec.md)) for the 5-layer CCM budget model, Rust-Python token parity formula, directive conflict grammar, Jaccard deduplication threshold, and 6-tool MCP contract.

## Why Teams Need This — User & Customer Pain Points Solved

| Team / Buyer Pain | Root Cause | How `context-cascade` Solves It |
| :--- | :--- | :--- |
| **Attention Dilution in `AGENTS.md`** | Monolithic root instruction files exceed 2,000 tokens, crowding out task context. | Enforces `L0` (`2000`) through `L4` (`12000`) token budgets (`CC001`) and `optimize` splits heavy sections into `ccm/standards/*.md` JIT pointers. |
| **Silent KV-Cache Thrashing** | Volatile timestamps, `session_id`, or `uuid` lines in the top 25% of `L0` invalidate LLM prefix caches every turn. | `volatile_head_hits` (`CC005`) flags unstable prefix lines; `optimize` moves volatile metadata into a trailing HTML comment. |
| **Contradictory Agent Rules** | Multiple teams append `must` vs `never` rules or mismatched numeric limits across files. | AST directive extractor detects opposing `POSITIVE`/`NEGATIVE` polarities (`CC002`) and numeric limit mismatches (`CC003`). |
| **Copy-Pasted Rule Drift** | Duplicate guidance across domain and skill files drifts out of sync. | Cross-file 4-shingle Jaccard similarity (`>= 0.65`) flags SSOT duplicates (`CC004`) alongside broken links (`CC006`) and orphan files (`CC007`). |
| **Non-Deterministic Token Counts** | CI checks vary when tokenizers differ across environments. | Pure Safe Rust worker (`context-cascade-worker`) and Python fallback compute bit-identical integer token counts and FNV-1a digests. |

## Quickstart

```bash
pip install -e .
context-cascade lint . --budget 2000 --ci
context-cascade optimize AGENTS.md --budget 2000 --out-dir ./cascade_out
```

## 5-Layer Cascade Model (`L0–L4`)

```text
L0 (Root Router <= 2000 tok) -> L1 (Domain <= 3000) -> L2 (Skill <= 6000) -> L3 (Standards <= 4000) -> L4 (Appendices <= 12000)
```

## Runnable Examples (CLI, Python SDK, MCP JSON-RPC)

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).

### CLI

```bash
context-cascade lint ./my_instructions --budget 2000 --ci
context-cascade optimize AGENTS.md --budget 2000 --out-dir ./cascade_out
context-cascade graph ./cascade_out --format mermaid
```

### Python SDK

```python
from context_cascade.linter import lint_bundle
from context_cascade.optimizer import optimize_instruction_text

plan = optimize_instruction_text("# AGENTS\n\n## Rules\nAlways run pytest.\n", budget=2000)
report = lint_bundle({"AGENTS.md": plan.l0_content}, l0_budget=2000)
print(report.passed, report.total_tokens)
```

### Stdio MCP JSON-RPC 2.0

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"cascade_kv_audit","arguments":{"text":"# AGENTS\nAlways run tests.\n"}}}' | context-cascade-mcp
```

## When NOT to Use

Do **not** use `context-cascade` to pack cross-session chat transcripts (use `handoff-pack`) or compress runtime prose articles via prosodic pauses (use `pause-effect`). `context-cascade` governs static instruction repositories (`AGENTS.md`, `SKILL.md`, `standards/`).

## Competitive Comparison Matrix

| Capability | `context-cascade` | LLMLingua / LongLLMLingua | Repomix | Gitingest | Mem0 / Letta |
| :--- | :--- | :--- | :--- | :--- | :--- |
| L0–L4 instruction budget linting (`CC001`) | Built-in | Token pruning only | Token count only | Digest only | Runtime memory |
| KV-cache prefix volatility check (`CC005`) | Built-in | No | No | No | No |
| Directive conflict & Jaccard SSOT (`CC002–CC004`) | Built-in | No | No | No | Fact dedup (Mem0) |
| Runtime dependencies | `0` (pure stdlib) | PyTorch + HF models | Node.js / npm | Python web/CLI | Vector DB + LLM API |
| Native Rust worker | Optional (`#![forbid(unsafe_code)]`) | No | No | No | No |
| Stdio MCP server | Built-in (6 tools) | None | Optional MCP | None | REST / SDK |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the dual-plane pipeline and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for the full comparison against LLMLingua, LongLLMLingua, Repomix, Gitingest, Mem0, and Letta.
