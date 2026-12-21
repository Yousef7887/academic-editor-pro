"""Command-line interface: `hap` (also `python -m humanizer_academic`).

Exit codes: 0 = no error-level findings and no change needing approval; 1 = errors found or an
integrity comparison needs the author's approval; 2 = usage or input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, api
from .engines import voice
from .io import read
from .models import Severity
from .report import RENDERERS
from .rules import load_rules


def _csv(s: str | None) -> set[str]:
    return {x.strip() for x in s.split(",") if x.strip()} if s else set()


def _emit(rep, args) -> None:
    out = RENDERERS[args.format](rep, arabic=getattr(args, "arabic", False))
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"Report written to {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(out if out.endswith("\n") else out + "\n")


def _exit_code(rep) -> int:
    if any(f.severity == Severity.ERROR for f in rep.findings):
        return 1
    if rep.integrity and rep.integrity.get("requires_author_approval"):
        return 1
    return 0


def _add_output(p):
    p.add_argument("--format", choices=sorted(RENDERERS), default="text")
    p.add_argument("--out", help="Write the report to this file instead of stdout.")
    p.add_argument("--arabic", action="store_true", help="Use Arabic explanations where available.")


def cmd_check(args) -> int:
    doc = read(args.file)
    exclude = set(api.DEFAULT_EXCLUDE) if args.exclude is None else _csv(args.exclude)
    exclude -= _csv(args.include)
    unknown = exclude - api.EXCLUDABLE
    if unknown:
        raise SystemExit(f"Unknown --exclude value(s): {', '.join(sorted(unknown))}")
    rep = api.analyze(doc.text, mode=args.mode, lang=args.lang, exclude=exclude, enable=_csv(args.enable),
                      disable=_csv(args.disable), min_severity=args.min_severity, name=doc.name)
    rep.notes = doc.warnings + rep.notes
    if args.profile:
        result, vf = voice.check(doc.text, voice.load(Path(args.profile)))
        rep.findings += api.filter_findings(vf, mode=args.mode, disable=_csv(args.disable), min_severity=args.min_severity)
        for line in _voice_status_lines(result, False):
            rep.notes.append(line)
        rep.checks_run.append(f"voice profile ({result.get('status')})")
    if args.against:
        prev = read(args.against)
        cmp = api.compare(prev.text, doc.text, name=doc.name)
        rep.integrity = cmp.integrity
        rep.findings += cmp.findings
    _emit(rep, args)
    return _exit_code(rep)


def cmd_compare(args) -> int:
    a, b = read(args.original), read(args.edited)
    terms = []
    if args.terms:
        terms = [t.strip() for t in Path(args.terms).read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]
    rep = api.compare(a.text, b.text, terms=terms, name=b.name)
    rep.notes = a.warnings + b.warnings
    _emit(rep, args)
    return _exit_code(rep)


def cmd_bilingual(args) -> int:
    a, b = read(args.arabic_file), read(args.english_file)
    rep = api.bilingual(a.text, b.text, name=f"{a.name} <> {b.name}")
    _emit(rep, args)
    return _exit_code(rep)


def cmd_fix(args) -> int:
    src = Path(args.file)
    dst = Path(args.out_file)
    if dst.resolve() == src.resolve():
        raise SystemExit("Refusing to overwrite the original; choose a different --output file.")
    if dst.exists() and not args.force:
        raise SystemExit(f"{dst} exists; pass --force to replace it.")
    if src.suffix.lower() not in (".txt", ".md", ".markdown"):
        raise SystemExit("`fix` works on .txt and .md only, so that document formatting is never lost.")
    text = src.read_text(encoding="utf-8-sig")
    fixed, log = api.fix(text, _csv(args.rules) or None)
    dst.write_text(fixed, encoding="utf-8")
    cmp = api.compare(text, fixed, name=dst.name)
    payload = {"output": str(dst), "applied": log, "integrity": cmp.integrity}
    print(json.dumps(payload, ensure_ascii=False, indent=2) if args.format == "json" else
          "\n".join([f"{c['rule_id']}: {c['original']} -> {c['replacement']}" for c in log] +
                    [f"{len(log)} change(s) written to {dst}. Integrity: {cmp.integrity['summary'] or 'no protected changes'}"]))
    return 0


def _voice_status_lines(result: dict, arabic: bool) -> list[str]:
    status = result.get("status", "")
    lines = []
    suff = result.get("sufficiency")
    if suff:
        lines.append(f"Sample sufficiency ({result['language']}): {suff['level']} - {suff['reason_ar'] if arabic else suff['reason']}")
    if status in ("insufficient", "no_profile_for_language", "not_judged"):
        lines.append(("لم يُحكم على صوت الباحث: " + result["reason_ar"]) if arabic else
                     f"Voice drift NOT judged: {result['reason']}")
    return lines


def cmd_voice(args) -> int:
    if args.action == "build":
        prof = voice.build([Path(p) for p in args.paths], consent_confirmed=args.own_writing, lang=args.lang)
        voice.save(prof, Path(args.profile))
        print(f"Profile saved to {args.profile}: aggregate style metrics and counts of built-in marker words only; "
              "no sentences, no file names and no free text are stored. Built locally.")
        for code, entry in prof["languages"].items():
            s = entry["sufficiency"]
            print(f"  {code}: {entry['metrics']['words']} words, {entry['metrics']['samples']} sample(s) -> {s['level']}. "
                  f"{s['reason_ar'] if args.arabic else s['reason']}")
        skipped = [s["sample"] for s in prof["sources"] if not s["used"]]
        if skipped:
            print(f"  Not used (mixed or no Arabic/English): sample(s) {', '.join(map(str, skipped))}. Split by language or pass --lang.")
        print(f"Keep the profile out of version control. Delete with: hap voice delete --profile {args.profile}")
        return 0
    if args.action == "show":
        print(json.dumps(voice.summary(voice.load(Path(args.profile))), ensure_ascii=False, indent=2))
        return 0
    if args.action == "delete":
        print("Deleted." if voice.delete(Path(args.profile)) else "No such profile.")
        return 0
    edited = read(args.paths[0]).text
    original = read(args.original).text if args.original else None
    result, findings = voice.check(edited, voice.load(Path(args.profile)), original)
    notes = [] if args.no_notes else api.editorial_notes(edited, result["language"])
    if args.format == "json":
        print(json.dumps({"result": result, "findings": [f.to_dict() for f in findings],
                          "editorial_notes": [f.to_dict() for f in notes]}, ensure_ascii=False, indent=2))
    else:
        for line in _voice_status_lines(result, args.arabic):
            print(line)
        for f in findings:
            print(f"[{f.severity.value}] {f.rule_id}: {f.message_ar if args.arabic else f.message}")
        print(f"{len(findings)} voice drift indicator(s). {result['note']}")
        for f in notes:
            print(f"{f.line}:{f.column} [note] {f.rule_id}: {f.message_ar if args.arabic else f.message}")
        if notes:
            print(f"{len(notes)} editorial note(s) on pattern, repetition and reference clarity. Nothing was rewritten.")
    return 0


def cmd_rules(args) -> int:
    rows = [r for r in load_rules() if not args.engine or r.engine == args.engine]
    if args.format == "json":
        print(json.dumps([{"id": r.id, "engine": r.engine, "lang": r.lang, "category": r.category, "severity": r.severity.value,
                           "enabled": r.enabled, "autofix": r.autofix, "message": r.message, "source": r.source} for r in rows],
                         ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"{r.id:34} {r.engine:10} {r.severity.value:8} {r.category:12} {'on ' if r.enabled else 'off'} {r.message[:70]}")
        print(f"{len(rows)} declarative rule(s); programmatic checks are listed in docs/rules.md.")
    return 0


def cmd_modes(args) -> int:
    for m in api.load_modes().values():
        star = " (default)" if m.default else ""
        print(f"{m.id:11} {m.name}{star} | {m.name_ar}\n            {m.purpose}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hap",
        description="Academic Editor Pro | المحرّر الأكاديمي: local advisory review of Arabic and English academic writing. "
                    "Formerly known as Humanizer Academic Pro; the `hap` command and package name are unchanged.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", aliases=["audit"], help="Review a manuscript (TXT, MD, DOCX; PDF if pypdf is installed).")
    c.add_argument("file", help="Input file, or - for stdin.")
    c.add_argument("--mode", default="audit", help="Operating mode (see `hap modes`).")
    c.add_argument("--lang", choices=["auto", "ar", "en"], default="auto")
    c.add_argument("--exclude", help="Comma list of regions to skip: references,code,blockquotes,tables,headings,quotes. Default: references,code,blockquotes.")
    c.add_argument("--include", help="Remove regions from the exclusion list (e.g. --include references).")
    c.add_argument("--enable", help="Comma list of rule ids to enable (including rules off by default).")
    c.add_argument("--disable", help="Comma list of rule ids to disable.")
    c.add_argument("--min-severity", choices=[s.value for s in Severity])
    c.add_argument("--against", help="Previous approved version: add an integrity comparison.")
    c.add_argument("--profile", help="Author Voice profile (from `hap voice build`): add voice drift indicators.")
    _add_output(c)
    c.set_defaults(func=cmd_check)

    k = sub.add_parser("compare", help="Integrity Guard: compare original and edited versions.")
    k.add_argument("original")
    k.add_argument("edited")
    k.add_argument("--terms", help="File with one protected term per line.")
    _add_output(k)
    k.set_defaults(func=cmd_compare)

    b = sub.add_parser("bilingual", help="Compare protected values between Arabic and English versions.")
    b.add_argument("arabic_file")
    b.add_argument("english_file")
    _add_output(b)
    b.set_defaults(func=cmd_bilingual)

    f = sub.add_parser("fix", help="Write a NEW file with unambiguous orthography fixes applied, plus an integrity check.")
    f.add_argument("file")
    f.add_argument("-o", "--output", dest="out_file", required=True)
    f.add_argument("--rules", help="Restrict to these autofix rule ids.")
    f.add_argument("--force", action="store_true")
    f.add_argument("--format", choices=["text", "json"], default="text")
    f.set_defaults(func=cmd_fix)

    v = sub.add_parser(
        "voice", help="Author Voice | صوت الباحث: optional local profile from your own samples: build | check | show | delete.",
        description="Author Voice | صوت الباحث. Optional. Build a profile from samples of your own writing that you choose; "
                    "Arabic and English are profiled separately. Runs locally with no network; the profile keeps aggregate "
                    "style metrics and counts of a built-in list of marker words only (no sentences, no file names, "
                    "no free text). `show` prints exactly what is stored. If the samples are too short, the tool says so and "
                    "does not judge. `check` also lists editorial notes on pattern, repetition and reference clarity. "
                    "Nothing is rewritten, and no indicator is evidence of AI use.")
    v.add_argument("action", choices=["build", "check", "show", "delete"])
    v.add_argument("paths", nargs="*", help="build: your own writing samples; check: the edited text.")
    v.add_argument("--profile", required=True, help="Profile JSON path (local file; keep it out of version control).")
    v.add_argument("--original", help="check: the original text, so connectors already present are not flagged.")
    v.add_argument("--lang", choices=["auto", "ar", "en"], default="auto",
                   help="build: language of the samples (default: detected per sample; mixed samples are skipped).")
    v.add_argument("--no-notes", action="store_true", help="check: omit the editorial notes.")
    v.add_argument("--own-writing", action="store_true",
                   help="build: confirm the samples are your own writing (stored as true/false only; no text is stored).")
    v.add_argument("--format", choices=["text", "json"], default="text")
    v.add_argument("--arabic", action="store_true")
    v.set_defaults(func=cmd_voice)

    r = sub.add_parser("rules", help="List declarative rules.")
    r.add_argument("--engine")
    r.add_argument("--format", choices=["text", "json"], default="text")
    r.set_defaults(func=cmd_rules)

    m = sub.add_parser("modes", help="List operating modes.")
    m.set_defaults(func=cmd_modes)
    return p


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "voice" and args.action in ("build", "check") and not args.paths:
        parser.error("voice build/check needs at least one input file")
    try:
        return args.func(args)
    except (OSError, UnicodeError, ValueError, RuntimeError) as e:
        print(f"hap: error: {e}", file=sys.stderr)
        return 2
