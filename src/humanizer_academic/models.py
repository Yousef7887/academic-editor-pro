"""Shared data types."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class Severity(str, Enum):  # noqa: UP042 - str mixin keeps JSON and comparisons simple
    """How sure the tool is, and what the author is expected to do.

    error    -- a confirmed error under a standard rule (high confidence in context).
    review   -- needs a human decision: possibly an error, a changed fact, or a risky claim.
    style    -- a stylistic preference; acceptable as written.
    variant  -- an acceptable alternative form; reported for consistency only.
    """

    ERROR = "error"
    REVIEW = "review"
    STYLE = "style"
    VARIANT = "variant"

    @property
    def rank(self) -> int:
        return {"error": 3, "review": 2, "style": 1, "variant": 0}[self.value]

    @property
    def label_ar(self) -> str:
        return {
            "error": "خطأ مؤكد",
            "review": "يحتاج مراجعة بشرية",
            "style": "تفضيل أسلوبي",
            "variant": "وجه جائز",
        }[self.value]


@dataclass
class Finding:
    rule_id: str
    severity: Severity
    category: str
    engine: str
    message: str
    start: int = 0
    end: int = 0
    line: int = 0
    column: int = 0
    fragment: str = ""
    suggestions: list[str] = field(default_factory=list)
    message_ar: str = ""
    source: str = ""
    deterministic: bool = True
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["severity"] = self.severity.value
        return d


@dataclass
class Report:
    tool: str
    version: str
    mode: str
    input_name: str
    language: str
    findings: list[Finding] = field(default_factory=list)
    integrity: dict | None = None
    notes: list[str] = field(default_factory=list)
    checks_run: list[str] = field(default_factory=list)
    checks_not_run: list[str] = field(default_factory=list)

    LIMITATION = (
        "Advisory checks only. Not an AI detector, not a complete grammar checker, and not proof "
        "of semantic equivalence. Every flag needs a human decision."
    )

    def counts(self) -> dict[str, int]:
        out = {s.value: 0 for s in Severity}
        for f in self.findings:
            out[f.severity.value] += 1
        return out

    def to_dict(self) -> dict:
        return {
            "tool": self.tool,
            "version": self.version,
            "mode": self.mode,
            "input": self.input_name,
            "language": self.language,
            "counts": self.counts(),
            "findings": [f.to_dict() for f in self.findings],
            "integrity": self.integrity,
            "checks_run": self.checks_run,
            "checks_not_run": self.checks_not_run,
            "notes": self.notes,
            "limitation": self.LIMITATION,
        }
