#!/usr/bin/env python3
"""Provenance aid: count verbatim 8-word passages shared between an external file and this repository.

  python tools/overlap_check.py path/to/original_SKILL.md [--n 8]

Prints the number of shared word 8-grams and up to 20 examples. Zero shared passages is evidence of
independent wording, not legal advice.
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN = ["SKILL.md", "README.md", "README.ar.md", "references", "rules", "src", "docs"]


def grams(text: str, n: int) -> set[str]:
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("external")
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    ext = grams(Path(a.external).read_text(encoding="utf-8", errors="ignore"), a.n)
    ours = set()
    for item in SCAN:
        p = ROOT / item
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.suffix in (".md", ".py", ".toml")]
        for f in files:
            if f.name != "overlap_check.py":
                ours |= grams(f.read_text(encoding="utf-8", errors="ignore"), a.n)
    shared = sorted(ext & ours)
    print(f"{len(shared)} shared {a.n}-word passage(s)")
    for s in shared[:20]:
        print(" -", s)


if __name__ == "__main__":
    main()
