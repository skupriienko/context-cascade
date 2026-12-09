"""Data models for 5-layer Cascade Context Mapping (L0..L4)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class CascadeLayer(str, Enum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"


DEFAULT_LAYER_BUDGETS: dict[CascadeLayer, int] = {
    CascadeLayer.L0: 2000,
    CascadeLayer.L1: 3000,
    CascadeLayer.L2: 6000,
    CascadeLayer.L3: 4000,
    CascadeLayer.L4: 12000,
}


@dataclass(frozen=True)
class DirectiveRule:
    file_path: str
    section_title: str
    polarity: str
    subject_key: str
    numeric_limit: float | None
    raw_line: str


@dataclass(frozen=True)
class SectionNode:
    title: str
    level: int
    body: str
    tokens: int
    links: tuple[str, ...]
    directives: tuple[DirectiveRule, ...]


@dataclass(frozen=True)
class ParsedInstructionFile:
    path: str
    layer: CascadeLayer
    tokens: int
    volatile_head_hits: int
    links: tuple[str, ...]
    sections: tuple[SectionNode, ...]
    directives: tuple[DirectiveRule, ...]


@dataclass(frozen=True)
class LintIssue:
    rule_id: str
    severity: str
    file_path: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "file_path": self.file_path,
            "message": self.message,
        }


@dataclass(frozen=True)
class LintReport:
    target: str
    passed: bool
    total_tokens: int
    file_count: int
    issues: tuple[LintIssue, ...]
    files: tuple[ParsedInstructionFile, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "passed": self.passed,
            "total_tokens": self.total_tokens,
            "file_count": self.file_count,
            "issues": [i.to_dict() for i in self.issues],
            "files": [
                {
                    "path": f.path,
                    "layer": f.layer.value,
                    "tokens": f.tokens,
                    "volatile_head_hits": f.volatile_head_hits,
                    "links": list(f.links),
                }
                for f in self.files
            ],
        }


@dataclass(frozen=True)
class SplitArtifact:
    rel_path: str
    title: str
    tokens: int
    content: str


@dataclass(frozen=True)
class OptimizePlan:
    original_tokens: int
    optimized_l0_tokens: int
    budget: int
    l0_content: str
    extracted_files: tuple[SplitArtifact, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_tokens": self.original_tokens,
            "optimized_l0_tokens": self.optimized_l0_tokens,
            "budget": self.budget,
            "extracted_count": len(self.extracted_files),
            "extracted_paths": [a.rel_path for a in self.extracted_files],
            "l0_content": self.l0_content,
        }
