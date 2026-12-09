# Architecture and Rationale

## 1. Problem Statement
Monolithic instruction files exceed L0 attention budgets, duplicate rules across files, and place volatile timestamps in the prompt prefix, invalidating LLM KV caches.

## 2. Architecture
- **Pure Safe Rust Worker (`context-cascade-worker`)**: Computes exact token estimates, fenced code-block token shares, KV-cache volatile head hits, and normalized shingle digests over a hex-framed stdio pipe.
- **1:1 Python Fallback (`rust_core/fallback.py`)**: Guarantees identical integer counts when the Rust binary is unavailable.
- **AST Directive & SSOT Linter (`linter.py`)**: Detects opposing `POSITIVE`/`NEGATIVE` norms, numeric limit mismatches, Jaccard `>= 0.65` duplicate sections, broken links, and unreachable orphans.
- **Progressive-Disclosure Optimizer (`optimizer.py`)**: Extracts heavy sections into `ccm/standards/*.md` and stabilizes the L0 prefix.
