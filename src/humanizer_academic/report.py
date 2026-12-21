"""Render reports as text, JSON, Markdown or self-contained HTML (no scripts, no external resources)."""
from __future__ import annotations

import html
import json

from .models import Report

SEV_ORDER = ["error", "review", "style", "variant"]


def to_json(rep: Report) -> str:
    return json.dumps(rep.to_dict(), ensure_ascii=False, indent=2)


def to_text(rep: Report, arabic: bool = False) -> str:
    lines = []
    for f in rep.findings:
        msg = f.message_ar if arabic and f.message_ar else f.message
        sug = f"  -> {' | '.join(f.suggestions)}" if f.suggestions else ""
        lines.append(f"{f.line}:{f.column} [{f.severity.value}] {f.rule_id}: {f.fragment.strip()[:80]} - {msg}{sug}")
    c = rep.counts()
    lines.append(f"{len(rep.findings)} finding(s): " + ", ".join(f"{k} {c[k]}" for k in SEV_ORDER))
    if rep.integrity:
        s = rep.integrity
        lines.append(f"Integrity: {s['sentences_unchanged']}/{s['sentences_original']} sentences unchanged; changes by type: {s['summary'] or 'none'}")
        lines.append("Author approval required." if s["requires_author_approval"] else "No protected or meaning-marker changes detected.")
    for n in rep.notes:
        lines.append(f"Note: {n}")
    lines.append(rep.LIMITATION)
    return "\n".join(lines)


def _md_cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ").strip()


def to_markdown(rep: Report, arabic: bool = False) -> str:
    c = rep.counts()
    out = ["# Academic Editor Pro | المحرّر الأكاديمي: report", "",
           f"- Input: `{rep.input_name}`  ", f"- Mode: `{rep.mode}`  ", f"- Detected language: `{rep.language}`  ",
           f"- Version: {rep.version}", "",
           "| Severity | Count |", "|---|---|"] + [f"| {k} | {c[k]} |" for k in SEV_ORDER] + [""]
    if rep.findings:
        out += ["| Line:Col | Severity | Rule | Text | Suggestion | Reason |", "|---|---|---|---|---|---|"]
        for f in rep.findings:
            msg = f.message_ar if arabic and f.message_ar else f.message
            out.append(f"| {f.line}:{f.column} | {f.severity.value} | `{f.rule_id}` | {_md_cell(f.fragment[:80])} | "
                       f"{_md_cell(' / '.join(f.suggestions))} | {_md_cell(msg)} |")
        out.append("")
    if rep.integrity:
        s = rep.integrity
        out += ["## Integrity comparison", "",
                f"{s['sentences_unchanged']} of {s['sentences_original']} original sentences unchanged; "
                f"{s['sentences_edited']} sentences in the edited text.", ""]
        if s["changes"]:
            out += ["| # | Change type | Severity | Original | Edited | Removed | Added | Approve? |", "|---|---|---|---|---|---|---|---|"]
            for i, ch in enumerate(s["changes"], 1):
                out.append(f"| {i} | {ch['category']} | {ch['severity']} | {_md_cell(ch['original'][:140])} | {_md_cell(ch['edited'][:140])} | "
                           f"{_md_cell(json.dumps(ch['removed'], ensure_ascii=False))} | {_md_cell(json.dumps(ch['added'], ensure_ascii=False))} | ☐ |")
            out.append("")
        for mv in s["moved"]:
            out.append(f"- Moved {mv['item_type']} `{mv['item']}`: check it still belongs to the same variable and group.")
        out.append("")
    out += ["## Checks run", ""] + [f"- {x}" for x in rep.checks_run] + ["", "## Not checked automatically", ""] + [f"- {x}" for x in rep.checks_not_run]
    if rep.notes:
        out += ["", "## Notes", ""] + [f"- {n}" for n in rep.notes]
    out += ["", f"_{rep.LIMITATION}_", ""]
    return "\n".join(out)


def to_html(rep: Report, arabic: bool = False) -> str:
    e = html.escape
    c = rep.counts()
    rows = []
    for f in rep.findings:
        msg = f.message_ar if arabic and f.message_ar else f.message
        rows.append(
            f"<tr class='{e(f.severity.value)}'><td>{f.line}:{f.column}</td><td>{e(f.severity.value)}</td><td><code>{e(f.rule_id)}</code></td>"
            f"<td dir='auto'>{e(f.fragment[:120])}</td><td dir='auto'>{e(' / '.join(f.suggestions))}</td><td dir='auto'>{e(msg)}</td></tr>"
        )
    integ = ""
    if rep.integrity:
        s = rep.integrity
        irows = "".join(
            f"<tr class='{e(ch['severity'])}'><td>{e(ch['category'])}</td><td>{e(ch['severity'])}</td><td dir='auto'>{e(ch['original'][:300])}</td>"
            f"<td dir='auto'>{e(ch['edited'][:300])}</td><td dir='auto'>{e(json.dumps(ch['removed'], ensure_ascii=False))}</td>"
            f"<td dir='auto'>{e(json.dumps(ch['added'], ensure_ascii=False))}</td></tr>"
            for ch in s["changes"]
        )
        integ = (f"<h2>Integrity comparison</h2><p>{s['sentences_unchanged']} / {s['sentences_original']} sentences unchanged.</p>"
                 f"<table><tr><th>Type</th><th>Severity</th><th>Original</th><th>Edited</th><th>Removed</th><th>Added</th></tr>{irows}</table>")
    lang = "ar" if arabic else "en"
    direction = "rtl" if arabic else "ltr"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Academic Editor Pro | المحرّر الأكاديمي: report</title>
<style>
body{{font-family:system-ui,"Segoe UI","Noto Naskh Arabic",Tahoma,sans-serif;margin:2rem;line-height:1.6;color:#1d1d1f}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}}td,th{{border:1px solid #d0d0d5;padding:.35rem .5rem;vertical-align:top;text-align:start}}
th{{background:#f2f2f5}}tr.error td:nth-child(2){{color:#a40000;font-weight:600}}tr.review td:nth-child(2){{color:#8a5a00;font-weight:600}}
code{{font-size:.85em}}.counts span{{margin-inline-end:1.2rem}}
</style></head><body>
<h1>Academic Editor Pro | المحرّر الأكاديمي</h1>
<p>{e(rep.input_name)} · mode <code>{e(rep.mode)}</code> · language {e(rep.language)} · v{e(rep.version)}</p>
<p class="counts">{''.join(f'<span>{k}: <b>{c[k]}</b></span>' for k in SEV_ORDER)}</p>
<table><tr><th>Line:Col</th><th>Severity</th><th>Rule</th><th>Text</th><th>Suggestion</th><th>Reason</th></tr>{''.join(rows)}</table>
{integ}
<h2>Not checked automatically</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in rep.checks_not_run)}</ul>
{''.join(f'<p>{e(n)}</p>' for n in rep.notes)}
<p><em>{e(rep.LIMITATION)}</em></p>
</body></html>
"""


RENDERERS = {"text": to_text, "json": lambda r, arabic=False: to_json(r), "md": to_markdown, "html": to_html}
