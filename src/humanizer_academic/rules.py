"""Load declarative rules from TOML files and run them.

Rules live in one central place (``rules/``) and are shared by the CLI, the Python API and the
skill bundles. Each rule carries its own positive and negative examples, which the test-suite
executes, so a rule cannot ship without evidence that it fires where it should and stays quiet
where it should not.
"""
from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .models import Finding, Severity

_HERE = Path(__file__).resolve().parent

# Arabic proclitics: conjunction, preposition and article, including the contracted lam (لل).
AR_PREFIX = r"(?P<pre>(?:[وف])?(?:[بكل]?ال|لل|[بكل])?)"
AR_BOUNDARY_L = r"(?<![\w\u064b-\u0652])"
AR_BOUNDARY_R = r"(?![\w\u064b-\u0652])"


_HAMZA_STEM = {"اداه": "أداة", "أداه": "أداة", "اهميه": "أهمية", "أهميه": "أهمية", "اجابه": "إجابة",
               "إجابه": "إجابة", "احصائيه": "إحصائية", "إحصائيه": "إحصائية"}


def rules_dir() -> Path:
    """Locate the central rules directory (env var, installed package, repo or skill layout)."""
    env = os.environ.get("HAP_RULES_DIR")
    candidates = [Path(env)] if env else []
    candidates += [_HERE / "rules", _HERE.parents[1] / "rules", _HERE.parent / "rules"]
    for c in candidates:
        if c.is_dir() and any(c.glob("*/*.toml")):
            return c
    raise FileNotFoundError("Could not locate the rules directory; set HAP_RULES_DIR.")


@dataclass
class Rule:
    id: str
    engine: str
    lang: str
    category: str
    severity: Severity
    message: str
    message_ar: str = ""
    pattern: str = ""
    words: list[str] = field(default_factory=list)
    arabic_prefixes: bool = False
    flags: str = ""
    suggest: dict | list | None = None
    exceptions: list[str] = field(default_factory=list)
    examples_bad: list[str] = field(default_factory=list)
    examples_good: list[str] = field(default_factory=list)
    source: str = ""
    enabled: bool = True
    autofix: bool = False
    suggest_final_taa: bool = False
    scan_protected: bool = False
    file: str = ""
    _rx: re.Pattern | None = None

    @property
    def regex(self) -> re.Pattern:
        if self._rx is None:
            fl = re.UNICODE
            if "i" in self.flags:
                fl |= re.IGNORECASE
            if "m" in self.flags:
                fl |= re.MULTILINE
            if self.words:
                alts = "|".join(sorted((re.escape(w) for w in self.words), key=len, reverse=True))
                pre = AR_PREFIX if self.arabic_prefixes else "(?P<pre>)"
                pat = f"{AR_BOUNDARY_L}{pre}(?P<w>{alts}){AR_BOUNDARY_R}"
            else:
                pat = self.pattern
            self._rx = re.compile(pat, fl)
        return self._rx

    def suggestions_for(self, m: re.Match) -> list[str]:
        if self.suggest_final_taa:
            gd = m.groupdict()
            w = gd.get("w") or m.group()
            w = _HAMZA_STEM.get(w, w[:-1] + "ة")
            return [(gd.get("pre") or "") + w]
        if not self.suggest:
            return []
        if isinstance(self.suggest, list):
            return list(self.suggest)
        gd = m.groupdict()
        key = gd.get("w") or m.group()
        val = self.suggest.get(key) or self.suggest.get(key.lower())
        if val is None:
            return []
        pre = gd.get("pre") or ""
        vals = val if isinstance(val, list) else [val]
        return [pre + v for v in vals]

    def run(self, text: str, masked: str) -> list[Finding]:
        out = []
        for m in self.regex.finditer(masked):
            frag = text[m.start(): m.end()]
            if frag.strip() in self.exceptions or (m.groupdict().get("w") in self.exceptions):
                continue
            if not frag.strip():  # whitespace-only match: show a little context
                frag = text[max(0, m.start() - 12): m.end() + 2]
            out.append(
                Finding(
                    rule_id=self.id,
                    severity=self.severity,
                    category=self.category,
                    engine=self.engine,
                    message=self.message,
                    message_ar=self.message_ar,
                    start=m.start(),
                    end=m.end(),
                    fragment=frag,
                    suggestions=self.suggestions_for(m),
                    source=self.source,
                )
            )
        return out


@lru_cache(maxsize=4)
def load_rules(path: str | None = None) -> tuple[Rule, ...]:
    root = Path(path) if path else rules_dir()
    rules: list[Rule] = []
    seen: set[str] = set()
    for f in sorted(root.glob("*/*.toml")):
        data = tomllib.loads(f.read_text(encoding="utf-8"))
        engine = f.parent.name
        defaults = data.get("defaults", {})
        for raw in data.get("rule", []):
            r = {**defaults, **raw}
            rid = r["id"]
            if rid in seen:
                raise ValueError(f"Duplicate rule id {rid} in {f}")
            seen.add(rid)
            rules.append(
                Rule(
                    id=rid,
                    engine={"ar": "arabic", "en": "english"}.get(engine, engine),
                    lang=r.get("lang", engine if engine in ("ar", "en") else "any"),
                    category=r["category"],
                    severity=Severity(r["severity"]),
                    message=r["message"],
                    message_ar=r.get("message_ar", ""),
                    pattern=r.get("pattern", ""),
                    words=r.get("words", []),
                    arabic_prefixes=r.get("arabic_prefixes", False),
                    flags=r.get("flags", ""),
                    suggest=r.get("suggest"),
                    exceptions=r.get("exceptions", []),
                    examples_bad=r.get("examples_bad", []),
                    examples_good=r.get("examples_good", []),
                    source=r.get("source", ""),
                    enabled=r.get("enabled", True),
                    autofix=r.get("autofix", False),
                    suggest_final_taa=r.get("suggest_final_taa", False),
                    scan_protected=r.get("scan_protected", engine in ("academic", "statistics")),
                    file=str(f.relative_to(root.parent)) if root.parent in f.parents else f.name,
                )
            )
    return tuple(rules)
