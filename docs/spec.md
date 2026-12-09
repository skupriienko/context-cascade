# context-cascade Technical Specification (v1.0.0)

## 1. Overview & Scope

`context-cascade` is a deterministic linter, progressive-disclosure optimizer, and 6-tool Stdio JSON-RPC 2.0 MCP server for AI-agent instruction repositories (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `standards/`). It enforces 5-layer Cascade Context Mapping (`L0..L4`) token budgets, KV-cache prefix stability, directive consistency, SSOT deduplication, and link-DAG reachability.

## 2. 5-Layer Cascade Context Mapping (`L0..L4`) Specification

Every Markdown instruction file is classified into one of five layers (`CascadeLayer`) with default token budgets (`DEFAULT_LAYER_BUDGETS`):

| Layer | Role | Default Budget (Tokens) | Frontmatter `ccm_layer` Aliases | Path / Filename Conventions |
| :---: | :--- | :-: | :--- | :--- |
| `L0` | Root Router | `2000` | `l0`, `root`, `root-router` | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `copilot-instructions.md` |
| `L1` | Domain Router | `3000` | `l1`, `domain`, `domain-router` | `*/ccm/README.md`, `catalog.yaml` |
| `L2` | Skill | `6000` | `l2`, `skill` | `SKILL.md` |
| `L3` | Standards & Rules | `4000` | `l3`, `standard`, `standards`, `rule`, `rules` | `standards/*`, `rules/*`, or default fallback |
| `L4` | References & Appendices | `12000` | `l4`, `reference`, `references`, `appendix`, `appendices` | `references/*`, `appendices/*` |

Frontmatter `ccm_layer:` (inspected in the first 1000 characters) takes precedence over filename/path heuristics.

## 3. Rust == Python Token & KV-Cache Prefix Stability Model

The Pure Safe Rust worker (`context-cascade-worker`, `#![forbid(unsafe_code)]`) and its 1:1 Python fallback (`rust_core/fallback.py`) compute bit-identical `TextMetrics` over hex-framed stdio:

### 3.1 Deterministic Token Estimation Formula

```text
estimated_tokens(raw) :=
    0                                                       if raw == ""
    (utf8_bytes + 3) // 4 + punct_count // 2 + nl_count // 2  otherwise
```

where `punct_count` counts ASCII punctuation characters (`string.punctuation`) and `nl_count` counts `\n` characters. `code_block_tokens` applies the identical formula to lines inside fenced ```` ``` ```` blocks.

### 3.2 KV-Cache Prefix Volatility Detection

LLM KV-cache prefixes break when volatile timestamps or session IDs appear near the top of `L0` prompts. `volatile_head_hits` scans the top 25% of lines:

```text
head_cutoff := 0 if total_lines == 0 else (total_lines + 3) // 4
```

A line with index `idx < head_cutoff` increments `volatile_head_hits` if its lowercase form contains any of `generated_at`, `timestamp`, `session_id`, `uuid`, `last_updated`, or an ASCII `YYYY-MM-DD` date (`\b\d{4}-\d{2}-\d{2}\b`). For `L0` files, `volatile_head_hits > 0` emits `CC005-KV-VOLATILE-HEAD` (`warning`).

### 3.3 Additional Parity Fields

- `fnv64_hex`: 64-bit FNV-1a (`0xcbf29ce484222325`, `0x100000001b3`) over raw UTF-8 bytes.
- `heading_count`: Non-fenced lines starting with `# `, `## `, or `### `.
- `link_count`: Total occurrences of `](`.
- `norm_shingle_hash`: FNV-1a hex digest of whitespace-joined lowercase ASCII alphanumeric tokens.

## 4. Directive Polarity Conflict Grammar

`extract_directives` scans non-heading lines in every section for normative polarity markers:

- **Negative polarity (`NEGATIVE`):** `\b(must\s+not|never|do\s+not|forbid|prohibit|cannot)\b` (checked first)
- **Positive polarity (`POSITIVE`):** `\b(must|always|require|enforce)\b`

For each matched line:
1. Extract `[A-Za-z0-9_]+` tokens, lowercase, and drop stopwords and pure-digit tokens.
2. Require `len(tokens) >= 2`; form `subject_key = " ".join(tokens[:4])`.
3. Extract optional first numeric value `(\d+(?:\.\d+)?)` as `numeric_limit: float | None`.

Across all files grouped by `subject_key`:
- **Polarity Conflict (`CC002-DIRECTIVE-CONFLICT`, severity `error`):** Both `POSITIVE` and `NEGATIVE` rules exist for the same `subject_key`.
- **Numeric Limit Mismatch (`CC003-LIMIT-MISMATCH`, severity `warning`):** `len({r.numeric_limit for r in rules if r.numeric_limit is not None}) > 1`.

## 5. Jaccard >= 0.65 SSOT Deduplication & Link DAG Rules

`_detect_duplicates` indexes sections across files where `section.tokens >= 40` and 4-word shingle set `sh = _shingles(body, k=4)` has `len(sh) >= 6`. For every cross-file pair `(p1, p2)` with `p1 != p2`:

```text
Jaccard(s1, s2) := |s1 ∩ s2| / |s1 ∪ s2|
```

If `Jaccard >= 0.65`, `CC004-SSOT-DUPLICATE` (`warning`) is emitted once per unordered file pair.

### 5.1 Complete Lint Rule Catalog

| Rule ID | Severity | Trigger Condition |
| :--- | :--- | :--- |
| `CC001-BUDGET-EXCEEDED` | `error` | `file.tokens > DEFAULT_LAYER_BUDGETS[file.layer]` (or custom `l0_budget`) |
| `CC002-DIRECTIVE-CONFLICT` | `error` | `POSITIVE` and `NEGATIVE` directives share `subject_key` |
| `CC003-LIMIT-MISMATCH` | `warning` | Multiple distinct `numeric_limit` values share `subject_key` |
| `CC004-SSOT-DUPLICATE` | `warning` | Cross-file section 4-shingle Jaccard `>= 0.65` |
| `CC005-KV-VOLATILE-HEAD` | `warning` | `L0` file has `volatile_head_hits > 0` in top 25% of lines |
| `CC006-BROKEN-LINK` | `error` | Relative Markdown link target missing from scanned bundle/directory |
| `CC007-ORPHAN-FILE` | `warning` | Non-`L0` file has zero inbound links when `file_count > 1` |

`LintReport.passed` is `True` iff zero issues have `severity == "error"`.

## 6. L0 -> L3 Progressive-Disclosure Splitter Specification

`optimize_instruction_text(raw, budget=2000, out_dir=None, l0_filename="AGENTS.md")`:

1. **No-Op Fast Path:** If `original_tokens <= budget` and `volatile_head_hits == 0`, returns `raw` unchanged with `extracted_files = ()`.
2. **Heavy-Section Extraction:** Ranks sections `1..N-1` (preserving index `0` preamble) by token count descending. Marks sections for extraction until `current_est <= int(budget * 0.85)` and `section.tokens < 180`, subtracting `max(0, section.tokens - 25)` per extracted section.
3. **Artifact Emission:** Each extracted section is written to `ccm/standards/<slug>.md` (with `_2`, `_3` collision suffixes) and replaced in `L0` under `## JIT Standards (L3)` as `- [<title>](ccm/standards/<slug>.md) — <one_line_summary>`.
4. **KV-Cache Head Stabilization:** Any remaining kept-section line matching `generated_at|timestamp|session_id|uuid|last_updated|\b20\d{2}-\d{2}-\d{2}\b` is stripped from the prefix and appended at the bottom of `L0` inside `<!-- Metadata: ... -->`.

## 7. CLI & 6-Tool Stdio JSON-RPC 2.0 MCP Contract

### 7.1 CLI Commands (`context-cascade`)

- `context-cascade lint <target> [--budget 2000] [--ci]`
- `context-cascade optimize <target> [--budget 2000] [--out-dir <dir>]`
- `context-cascade graph <target> [--format mermaid|json]`
- `context-cascade mcp` (or `context-cascade-mcp`)

### 7.2 MCP Server Contract (`protocolVersion: "2024-11-05"`, `MAX_MCP_CHARS = 8000`)

All responses are serialized as JSON and truncated to `8000` characters (`MAX_MCP_CHARS`).

| Tool Name | Input Arguments | Output |
| :--- | :--- | :--- |
| `cascade_lint` | `path` (str) or `files` (dict[str, str]), `budget` (int, default `2000`) | `LintReport` dict |
| `cascade_optimize` | `text` (str) or `path` (str), `budget` (int), `out_dir` (str, optional) | `OptimizePlan` dict |
| `cascade_conflicts` | `files` (dict[str, str]) | `{"conflict_count": int, "conflicts": list}` |
| `cascade_graph` | `path` (str) | `{"mermaid": str}` |
| `cascade_kv_audit` | `text` (str) | `{"volatile_head_hits": int, "stable_prefix": bool, "estimated_tokens": int}` |
| `cascade_budget` | `text` (str) | `TextMetrics` dict |
