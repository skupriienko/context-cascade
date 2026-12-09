# context-cascade

Flat 50 KB `AGENTS.md` and `CLAUDE.md` files degrade agent reasoning through attention dilution, KV-cache invalidation, and conflicting directives. `context-cascade` lints 5-layer Cascade Context Mapping (`L0–L4`) budgets, flags directive conflicts, and refactors bloated files into JIT cascades with a Pure Safe Rust core.

## Quickstart

```bash
pip install -e .
context-cascade lint . --budget 2000 --ci
context-cascade optimize AGENTS.md --budget 2000 --out-dir ./cascade_out
```

## 5-Layer Cascade Model (`L0–L4`)

```text
L0 (Root Router <= 2000 tok) -> L1 (Domain Router) -> L2 (Skill) -> L3 (Standards) -> L4 (Appendices)
```

## CLI & MCP Usage

- `context-cascade lint <dir> --budget 2000 --ci`
- `context-cascade optimize <file> --budget 2000 --out-dir <dir>`
- `context-cascade graph <dir> --format mermaid|json`
- `context-cascade mcp` (or `context-cascade-mcp`)

## When NOT to Use

Do **not** use `context-cascade` to pack cross-session chat transcripts (use `handoff-pack`) or compress runtime prose articles via prosodic pauses (use `pause-effect`). `context-cascade` governs static instruction repositories (`AGENTS.md`, `SKILL.md`, `standards/`).
