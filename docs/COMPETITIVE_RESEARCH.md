# context-cascade — Competitive Research

## Executive Summary

The context-management ecosystem for LLMs splits into **token-level statistical compressors** (**LLMLingua**, **LongLLMLingua**), **repository packagers** (**Repomix**, **Gitingest**), and **runtime agent memory layers** (**Mem0**, **Letta**, **Zep/Graphiti**). None of them govern *static instruction repositories* (`AGENTS.md`, `CLAUDE.md`, `SKILL.md`) with deterministic `L0–L4` token budgets, KV-cache prefix-volatility linting, directive-conflict detection (`must` vs `never`), and cross-file Jaccard SSOT deduplication.

`context-cascade` (`v1.0.1`) fills that specific pre-commit/CI governance gap with zero runtime dependencies, bit-identical Pure Safe Rust parity, and a 6-tool stdio MCP server.

## Key Research Findings

1. **Long-Context Degradation ("Lost in the Middle") Is Architectural**: Seminal research shows LLMs attend strongly to prompt beginnings and endings while degrading on facts buried in the middle of long contexts (https://arxiv.org/abs/2307.03172). Keeping `L0` root routers compact (`<=2,000` tokens) directly mitigates this failure mode.
2. **Naive KV-Cache Eviction Breaks Multi-Instruction Prompts**: Empirical audits such as *The Pitfalls of KV Cache Compression* show that compressed KV caches can look healthy on single-metric benchmarks while silently dropping constraints in multi-instruction system prompts (https://arxiv.org/abs/2510.00231).
3. **Attention Sinks Require Stable Prompt Prefixes**: *StreamingLLM* demonstrated how strongly autoregressive models depend on initial prefix tokens (https://arxiv.org/abs/2309.17453); volatile timestamps or `session_id` lines at the top of `AGENTS.md` thrash provider prefix caches every turn.
4. **Statistical Prompt Compression Risks Corrupting Exact Directives**: **LLMLingua** and **LongLLMLingua** (Microsoft Research) achieve high compression ratios using a small LM to drop low-perplexity tokens (https://github.com/microsoft/LLMLingua), which is great for RAG passages but unsafe for exact policy keywords like `never` or `<= 2000`.
5. **Codebase Packagers Solve Ingestion, Not Policy Governance**: **Repomix** (https://repomix.com/) and **Gitingest** (https://gitingest.com/) aggregate source code into clean LLM-friendly text digests, but do not check directive polarity conflicts, duplicate rule drift, or `L0–L4` instruction budgets.
6. **Agent Memory Frameworks Govern Runtime State, Not Static Specs**: **Mem0**, **Letta**, and **Zep (Graphiti)** manage evolving conversational facts and temporal knowledge graphs at runtime (https://github.com/mem0ai/mem0, https://www.letta.com/), whereas `context-cascade` lints version-controlled instruction files in Git.

## Competitor Profiles

### 1. LLMLingua & LongLLMLingua (Microsoft Research)
- **Category**: Open-source statistical prompt & KV-cache compression library (https://github.com/microsoft/LLMLingua).
- **Strengths**: Up to 20× token reduction on RAG chunks and long chat histories; LongLLMLingua directly targets "lost in the middle" via question-aware reordering.
- **Limitations**: Requires PyTorch and a small local LM (GPT-2/LLaMA); lossy token dropping can corrupt exact normative directives (`must`/`never`, numeric thresholds).

### 2. Repomix
- **Category**: Open-source CLI repository packager (https://repomix.com/).
- **Strengths**: Respects `.gitignore`, runs Secretlint scanning, uses Tree-sitter to extract signatures, and reports token counts for whole repos.
- **Limitations**: Requires Node.js/npm; focuses on packaging *source code* for ad-hoc prompts rather than linting `AGENTS.md` conflicts or KV-cache stability.

### 3. Gitingest
- **Category**: Open-source URL-to-text repository digest tool (https://gitingest.com/).
- **Strengths**: Zero-setup conversion of any GitHub repository URL into a linear `/llms.txt`-friendly text digest.
- **Limitations**: No static instruction linting, no `L0–L4` budget enforcement, no conflict detection, and no progressive-disclosure refactoring.

### 4. Mem0
- **Category**: Universal extraction-first agent memory API (https://github.com/mem0ai/mem0).
- **Strengths**: Lightweight per-turn fact retrieval (~150–300 tokens) combining vector storage and graph structures for user personalization.
- **Limitations**: Designed for *runtime conversational memory* backed by external stores and LLM extraction calls, not Git-versioned instruction files.

### 5. Letta (formerly MemGPT)
- **Category**: OS-inspired, agent-managed tiered memory framework (https://www.letta.com/).
- **Strengths**: Lets long-running autonomous agents page core memory blocks and archival storage via explicit tool calls.
- **Limitations**: Heavy runtime platform requiring a server loop; orthogonal to CI linting of static Markdown instructions.

### 6. Zep / Graphiti
- **Category**: Bi-temporal knowledge graph memory engine (https://github.com/getzep/graphiti).
- **Strengths**: Tracks validity windows and non-destructive fact succession when entity attributes change over time.
- **Limitations**: Focused on temporal runtime episodes rather than deterministic static `AGENTS.md` budget and KV-prefix checks.

## Multi-Dimensional Comparison Matrix

| Dimension | `context-cascade` | LLMLingua | Repomix | Gitingest | Mem0 | Letta |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Job** | Static `L0–L4` instruction lint & opt | Lossy token pruning | Source repo packager | URL-to-text digest | Runtime fact memory | Agent OS paging |
| **Token Budget Gates (`CC001`)** | `L0–L4` deterministic | Target ratio | Count only | Count only | Top-K retrieval | Block size |
| **KV-Cache Prefix Check (`CC005`)** | Built-in | No | No | No | No | No |
| **Conflict Detection (`CC002–CC003`)** | `must`/`never` + numeric | No | No | No | Fact dedup | Agent-managed |
| **Jaccard SSOT Deduplication** | 4-shingle `>= 0.65` | No | No | No | Embedding sim | No |
| **Lossless Exact Directives** | Yes (zero dropping) | No (lossy) | Yes | Yes | No (extracted) | Yes |
| **Runtime Dependencies** | `0` (pure stdlib) | PyTorch + HF | Node.js / npm | Python web/CLI | Vector DB + LLM | Server + DB |
| **Native Rust Worker** | Optional safe Rust | No | No | No | No | No |
| **Stdio MCP Server** | 6 built-in tools | None | Optional MCP | None | SDK/REST | Server API |
| **License** | Apache-2.0 | MIT | MIT | MIT | Apache-2.0 | Apache-2.0 |

## Architectural Differentiators

- **Deterministic, Lossless Refactoring**: Splits monolithic `AGENTS.md` sections into `ccm/standards/*.md` JIT pointers without altering normative wording.
- **CI-Ready Bit-Identical Counts**: Pure Safe Rust worker and `rust_core/fallback.py` agree identically across machines so CI gates never flake.
- **Complementary to Runtime Memory**: Works cleanly alongside **Mem0**, **Letta**, or **Zep/Graphiti**—`context-cascade` governs static rules while they govern dynamic state.

## When Competitors Are Strictly Superior

- Choose **LLMLingua / LongLLMLingua** when you need to **compress long, noisy RAG passages** by 5–20× using a small language model before calling an LLM API.
- Choose **Repomix** when you want to **bundle an entire source-code repository** (with Tree-sitter signature compression and Secretlint checks) into a single prompt file.
- Choose **Gitingest** when you want a **zero-setup web digest** of a remote GitHub URL without cloning it locally.
- Choose **Mem0** when you need **cross-session user personalization** and dynamic fact extraction at runtime.
- Choose **Letta** when building **long-running autonomous agents** that self-edit tiered memory blocks during execution.
- Choose **Zep / Graphiti** when your primary requirement is **bi-temporal tracking** of changing facts over time.

## Evaluation Methodology

Each tool was evaluated on documented upstream capabilities for managing LLM context: deterministic budget enforcement, KV-cache prefix stability, directive conflict detection, losslessness, runtime footprint, and agent/MCP integration. No synthetic latency benchmarks against external hosted services are claimed.

## Maintenance & Update Cadence

- **Quarterly**: Re-verify upstream links and capabilities for LLMLingua, Repomix, Gitingest, Mem0, Letta, and Zep/Graphiti.
- **Per Release**: Re-run `pytest -q --repos context-cascade` alongside `pytest -W error`.

## Sources & References

1. *Lost in the Middle: How Language Models Use Long Contexts* (Liu et al., arXiv): https://arxiv.org/abs/2307.03172
2. *The Pitfalls of KV Cache Compression* (arXiv): https://arxiv.org/abs/2510.00231
3. *StreamingLLM: Efficient Streaming Language Models with Attention Sinks* (arXiv): https://arxiv.org/abs/2309.17453
4. Microsoft LLMLingua / LongLLMLingua: https://github.com/microsoft/LLMLingua
5. Repomix — Pack your codebase into AI-friendly formats: https://repomix.com/
6. Gitingest — Turn any Git repository into a prompt-friendly digest: https://gitingest.com/
7. Mem0 — Universal memory layer for AI agents: https://github.com/mem0ai/mem0
8. Letta (formerly MemGPT): https://www.letta.com/
9. Graphiti (Zep) — Temporal knowledge graphs for agents: https://github.com/getzep/graphiti

## Deep-Dive Trade-Offs: Static Cascade vs. Dynamic Compression

1. **Predictability vs. Peak Ratio**:
   - **LLMLingua / LongLLMLingua** can compress unstructured prose by 5–20× dynamically, which helps when stuffing retrieved web pages into a finite context window.
   - However, dynamic perplexity-based dropping is **unsafe for normative rules** (`never push to main`, `<= 2000 tokens`, `must pass pytest`).
   - `context-cascade` keeps 100% of normative wording intact and achieves token savings structurally via `L0–L4` progressive disclosure (`ccm/standards/*.md`).

2. **Prefix-Cache Economics**:
   - Provider prompt caching rewards byte-identical leading prefixes across turns.
   - Even a single changing timestamp or `uuid` inside the top 25% of `AGENTS.md` invalidates the entire cached prefix.
   - `CC005` (`volatile_head_hits`) catches this statically in CI before it inflates API bills across thousands of agent turns.

3. **Multi-Team Governance**:
   - When multiple teams edit `AGENTS.md` and `SKILL.md` concurrently, contradictory rules (`CC002`/`CC003`) and copy-pasted drift (`CC004`) accumulate silently.
   - Running `context-cascade lint --ci` in pull requests turns instruction maintenance into a deterministic engineering check.

## Summary Recommendation

- Use **`context-cascade`** to govern version-controlled `AGENTS.md`, `CLAUDE.md`, `SKILL.md`, and `standards/` files in Git and CI.
- Pair it with **Repomix** or **Gitingest** when packaging *source code* for ad-hoc exploration.
- Pair it with **Mem0**, **Letta**, or **Zep / Graphiti** when your agent needs *runtime conversational memory*.
- Pair it with **LLMLingua / LongLLMLingua** only for *lossy compression of retrieved RAG passages*, never for normative system policies.

## Glossary

- **CCM (Cascade Context Mapping)**: 5-layer progressive-disclosure model (`L0` router to `L4` appendices).
- **JIT Pointer**: Concise link from `L0` to an `L3` standard file loaded only when the task needs it.
- **KV-Cache Prefix**: Leading prompt tokens cached by LLM inference servers across turns.
- **SSOT**: Single Source of Truth enforced via 4-shingle Jaccard similarity (`CC004`).
- **FNV-1a**: Fast non-cryptographic hash computed identically in Rust and Python for deterministic digests.
