#!/usr/bin/env python3
"""Run the bilingual benchmark and write results/latest.{json,md}.

Scoring
- Detection: micro precision/recall/F1 over (item, rule id) pairs. Gold labels prefixed GAP_ mark
  real problems no rule covers yet; they count as false negatives on purpose.
- Suggestion accuracy: share of gold fixes where the first suggestion equals the expected text.
- Autofix preservation: for every item, `fix()` must not change numbers, statistics, citations,
  quotations, URLs or DOIs (checked with the Integrity Guard).
- Integrity: micro P/R/F1 over (pair, change category).

These are software tests on author-written examples, not an expert validation (see docs/validation-protocol.md).
"""
from __future__ import annotations

import json
import platform
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from humanizer_academic import __version__  # noqa: E402
from humanizer_academic.api import analyze, fix  # noqa: E402
from humanizer_academic.engines.integrity import compare  # noqa: E402

PROTECTED = {"number", "statistic", "ci", "citation", "quote", "url", "doi"}


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def load(name):
    return [json.loads(x) for x in (HERE / "data" / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def detection():
    by_group = defaultdict(lambda: [0, 0, 0])
    errors, sugg_ok, sugg_n, preserved, clean_items, clean_ok = [], 0, 0, 0, 0, 0
    items = load("detection.jsonl")
    for it in items:
        rep = analyze(it["text"])
        pred = {f.rule_id for f in rep.findings}
        gold = set(it["expected"])
        group = "academic" if it["id"].startswith("ac") else it["lang"]
        tp, fp, fn = len(pred & gold), len(pred - gold), len(gold - pred)
        for g in (group, "all"):
            by_group[g][0] += tp; by_group[g][1] += fp; by_group[g][2] += fn
        if fp or fn:
            errors.append({"id": it["id"], "text": it["text"], "false_positive": sorted(pred - gold), "false_negative": sorted(gold - pred)})
        if not gold:
            clean_items += 1
            clean_ok += not pred
        for rid, want in it.get("expected_fix", {}).items():
            sugg_n += 1
            got = [f.suggestions[0] for f in rep.findings if f.rule_id == rid and f.suggestions]
            sugg_ok += bool(got) and got[0] == want
        fixed, _ = fix(it["text"])
        res, _ = compare(it["text"], fixed)
        preserved += not (PROTECTED & {c["category"] for c in res["changes"]})
    return {
        "items": len(items),
        "by_group": {g: prf(*v) for g, v in sorted(by_group.items())},
        "clean_items_without_any_flag": f"{clean_ok}/{clean_items}",
        "suggestion_accuracy": {"correct": sugg_ok, "total": sugg_n, "rate": round(sugg_ok / sugg_n, 3) if sugg_n else None},
        "autofix_protected_content_preserved": f"{preserved}/{len(items)}",
        "mismatches": errors,
    }


def integrity():
    tp = fp = fn = 0
    errors = []
    items = load("integrity.jsonl")
    for it in items:
        res, _ = compare(it["original"], it["edited"])
        pred = {c["category"] for c in res["changes"]} | {m["category"] for m in res["moved"]}
        gold = set(it["expected"])
        tp += len(pred & gold); fp += len(pred - gold); fn += len(gold - pred)
        if pred != gold:
            errors.append({"id": it["id"], "false_positive": sorted(pred - gold), "false_negative": sorted(gold - pred)})
    return {"pairs": len(items), "scores": prf(tp, fp, fn), "mismatches": errors}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    res = {
        "tool_version": __version__,
        "run_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "platform": platform.system(),
        "detection": detection(),
        "integrity": integrity(),
        "not_measured": ["Readability", "Meaning preservation of free rewriting (needs human raters)", "Expert agreement"],
        "caveat": "Author-written synthetic examples; the same team wrote rules and items, so scores are optimistic. Not an expert validation.",
    }
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    (out / "latest.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    d, i = res["detection"], res["integrity"]
    md = [f"# Benchmark results (v{__version__})", "", f"Run {res['run_utc']} on Python {res['python']} ({res['platform']}).", "",
          f"> {res['caveat']}", "", "## Detection", "", "| Group | TP | FP | FN | Precision | Recall | F1 |", "|---|---|---|---|---|---|---|"]
    for g, s in d["by_group"].items():
        md.append(f"| {g} | {s['tp']} | {s['fp']} | {s['fn']} | {s['precision']} | {s['recall']} | {s['f1']} |")
    md += ["", f"- Items: {d['items']}; clean items with no flag at all: {d['clean_items_without_any_flag']}",
           f"- Suggestion accuracy: {d['suggestion_accuracy']['correct']}/{d['suggestion_accuracy']['total']}",
           f"- Autofix left protected content unchanged: {d['autofix_protected_content_preserved']}", "",
           "### Mismatches (GAP_ = known uncovered problem)", ""]
    md += [f"- `{e['id']}` FP {e['false_positive']} FN {e['false_negative']}: {e['text']}" for e in d["mismatches"]]
    s = i["scores"]
    md += ["", "## Integrity Guard", "", f"Pairs: {i['pairs']}. Precision {s['precision']}, recall {s['recall']}, F1 {s['f1']} (TP {s['tp']}, FP {s['fp']}, FN {s['fn']}).", ""]
    md += [f"- `{e['id']}` FP {e['false_positive']} FN {e['false_negative']}" for e in i["mismatches"]]
    md += ["", "## Not measured", ""] + [f"- {x}" for x in res["not_measured"]] + [""]
    (out / "latest.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
