"""context-cascade: 5-layer CCM instruction linter, KV-cache auditor, and progressive-disclosure optimizer."""

from __future__ import annotations

from .linter import lint_bundle, lint_directory
from .models import (
    DEFAULT_LAYER_BUDGETS,
    CascadeLayer,
    DirectiveRule,
    LintIssue,
    LintReport,
    OptimizePlan,
    ParsedInstructionFile,
    SectionNode,
    SplitArtifact,
)
from .optimizer import build_cascade_mermaid, optimize_instruction_text
from .parser import classify_layer, extract_directives, parse_instruction_text
from .rust_core import TextMetrics, analyze_text, analyze_text_py

__version__ = "1.0.1"

__all__ = [
    "DEFAULT_LAYER_BUDGETS",
    "CascadeLayer",
    "DirectiveRule",
    "LintIssue",
    "LintReport",
    "OptimizePlan",
    "ParsedInstructionFile",
    "SectionNode",
    "SplitArtifact",
    "TextMetrics",
    "__version__",
    "analyze_text",
    "analyze_text_py",
    "build_cascade_mermaid",
    "classify_layer",
    "extract_directives",
    "lint_bundle",
    "lint_directory",
    "optimize_instruction_text",
    "parse_instruction_text",
]
