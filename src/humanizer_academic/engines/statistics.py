"""Statistical Consistency Engine.

Recomputes p values from reported test statistics and degrees of freedom (t, F, r, chi-square, z),
allowing for rounding of the reported numbers, and checks confidence intervals and sample sizes.
It flags inconsistencies; it never edits a value or reruns an analysis.
"""
from __future__ import annotations

import re

from .. import distributions as D
from ..models import Finding, Severity
from ..text import normalize_digits, paragraphs, sentences

NUM = r"[-+]?\d*\.?\d+"
SEP = r"\s*[,،;؛]\s*"
P_PART = rf"{SEP}p\s*(?P<op>=|<|>|≤|≥)\s*(?P<p>\d*\.?\d+)"

PATTERNS = {
    "t": re.compile(rf"(?<![\w])(?:t|ت)\s*\(\s*(?P<df>\d+(?:\.\d+)?)\s*\)\s*=\s*(?P<stat>{NUM}){P_PART}"),
    "F": re.compile(
        rf"(?<![\w])(?:F|ف)\s*\(\s*(?P<df1>\d+(?:\.\d+)?)\s*[,،]\s*(?P<df2>\d+(?:\.\d+)?)\s*\)\s*=\s*(?P<stat>{NUM}){P_PART}"
    ),
    "r": re.compile(rf"(?<![\w])(?:r|ر)\s*\(\s*(?P<df>\d+)\s*\)\s*=\s*(?P<stat>{NUM}){P_PART}"),
    "chi2": re.compile(
        rf"(?:χ2|χ²|chi2|chi-square|X2|كا2|كا²)\s*\(\s*(?P<df>\d+)(?:\s*[,،]\s*N\s*=\s*\d+)?\s*\)\s*=\s*(?P<stat>{NUM}){P_PART}",
        re.IGNORECASE,
    ),
    "z": re.compile(rf"(?<![\w])z\s*=\s*(?P<stat>{NUM}){P_PART}"),
}
ONE_TAILED = re.compile(r"one[- ]tailed|one[- ]sided|directional|أحادي الذيل|اتجاه واحد", re.I)
CI_PAIR = re.compile(
    rf"(?<![\w])(?P<sym>M|Mdiff|d|g|b|B|β|r|OR|RR|HR|MD)\s*=\s*(?P<v>{NUM}){SEP}(?:\d{{2}}\s?%\s*)?CI\s*\[\s*(?P<lo>{NUM})\s*[,،]\s*(?P<hi>{NUM})\s*\]"
)
N_TOTAL = re.compile(r"(?<![\w])N\s*=\s*(?P<v>\d+)")
N_GROUP = re.compile(r"(?<![\w])n\s*=\s*(?P<v>\d+)")

ALPHA = 0.05


def _decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def _p_of(kind: str, stat: float, m: re.Match, tails: int) -> float:
    if kind == "t":
        return D.p_t(stat, float(m["df"]), tails)
    if kind == "F":
        return D.p_f(stat, float(m["df1"]), float(m["df2"]))
    if kind == "r":
        return D.p_r(stat, float(m["df"]), tails)
    if kind == "chi2":
        return D.p_chi2(stat, float(m["df"]))
    return D.p_z(stat, tails)


def check_test(kind: str, m: re.Match, tails: int) -> dict | None:
    raw = m["stat"]
    stat = abs(float(raw))
    half = 0.5 * 10 ** (-_decimals(raw))
    lo_stat, hi_stat = max(stat - half, 0.0), stat + half
    if kind == "r":
        hi_stat = min(hi_stat, 0.999999)
        if stat >= 1:
            return None
    p_hi = _p_of(kind, lo_stat, m, tails)  # smaller statistic -> larger p
    p_lo = _p_of(kind, hi_stat, m, tails)
    p_point = _p_of(kind, stat, m, tails)
    rep = float(m["p"])
    op = m["op"]
    rhalf = 0.5 * 10 ** (-_decimals(m["p"]))
    if op == "=":
        consistent = not (rep + rhalf < p_lo or rep - rhalf > p_hi)
        reported_sig = rep < ALPHA
    elif op in "<≤":
        consistent = p_lo < rep or (op == "≤" and p_lo <= rep)
        reported_sig = rep <= ALPHA
    else:
        consistent = p_hi > rep
        reported_sig = False
    computed_sig_any = p_lo < ALPHA
    computed_sig_all = p_hi < ALPHA
    decision_error = (not consistent) and (
        (reported_sig and not computed_sig_any) or ((not reported_sig) and computed_sig_all)
    )
    return {
        "test": kind,
        "statistic": raw,
        "reported_p": f"{op} {m['p']}",
        "computed_p": round(p_point, 6),
        "computed_p_range": [round(p_lo, 6), round(p_hi, 6)],
        "tails": tails,
        "consistent": consistent,
        "decision_error": decision_error,
    }


def run(text: str) -> list[Finding]:
    norm = normalize_digits(text)
    out: list[Finding] = []
    sent_spans = sentences(norm)

    def sentence_of(pos: int) -> str:
        for a, b in sent_spans:
            if a <= pos < b:
                return norm[a:b]
        return ""

    for kind, rx in PATTERNS.items():
        for m in rx.finditer(norm):
            tails = 1 if ONE_TAILED.search(sentence_of(m.start())) else 2
            try:
                res = check_test(kind, m, tails)
            except (ValueError, ZeroDivisionError, OverflowError):
                res = None
            if res is None or res["consistent"]:
                continue
            lo, hi = res["computed_p_range"]
            if res["decision_error"]:
                rid, sev = "STATCHECK_DECISION_ERROR", Severity.ERROR
                msg_ar = "قيمة p المذكورة لا تتسق مع الإحصاءة ودرجات الحرية، والفرق يقلب قرار الدلالة عند .05."
            else:
                rid, sev = "STATCHECK_INCONSISTENT", Severity.REVIEW
                msg_ar = "قيمة p المذكورة لا تتسق مع الإحصاءة ودرجات الحرية بعد احتساب التقريب."
            out.append(
                Finding(
                    rule_id=rid,
                    severity=sev,
                    category="statistics",
                    engine="statistics",
                    message=(
                        f"Reported p ({res['reported_p']}) is inconsistent with {kind} = {res['statistic']} "
                        f"(recomputed {res['tails']}-tailed p between {lo:.4f} and {hi:.4f}). "
                        "Check the statistic, degrees of freedom, p value and tails against the output."
                    ),
                    message_ar=msg_ar,
                    start=m.start(),
                    end=m.end(),
                    fragment=text[m.start(): m.end()],
                    data=res,
                )
            )

    for m in CI_PAIR.finditer(norm):
        v, lo, hi = float(m["v"]), float(m["lo"]), float(m["hi"])
        if lo > hi:
            lo, hi = hi, lo
        if not (lo <= v <= hi):
            out.append(
                Finding(
                    rule_id="STAT_CI_EXCLUDES_ESTIMATE",
                    severity=Severity.ERROR,
                    category="statistics",
                    engine="statistics",
                    message="The point estimate lies outside its own confidence interval.",
                    message_ar="القيمة التقديرية تقع خارج فترة الثقة الخاصة بها.",
                    start=m.start(),
                    end=m.end(),
                    fragment=text[m.start(): m.end()],
                    data={"estimate": v, "ci": [lo, hi]},
                )
            )

    for a, b in paragraphs(norm):
        para = norm[a:b]
        totals = [int(x["v"]) for x in N_TOTAL.finditer(para)]
        groups = [int(x["v"]) for x in N_GROUP.finditer(para)]
        if len(totals) == 1 and len(groups) >= 2:
            total = totals[0]
            if sum(groups) != total and total not in groups and all(g < total for g in groups):
                m = N_TOTAL.search(para)
                out.append(
                    Finding(
                        rule_id="STAT_N_SUM_MISMATCH",
                        severity=Severity.REVIEW,
                        category="statistics",
                        engine="statistics",
                        message=(
                            f"Group sizes in this paragraph sum to {sum(groups)}, but N = {total}. "
                            "This may be correct (attrition, subgroups); otherwise check the counts."
                        ),
                        message_ar=f"مجموع أحجام المجموعات في الفقرة {sum(groups)} بينما N = {total}. قد يكون ذلك صحيحًا (تسرب، مجموعات فرعية)؛ وإلا فراجع الأعداد.",
                        start=a + m.start(),
                        end=a + m.end(),
                        fragment=text[a + m.start(): a + m.end()],
                        data={"N": total, "n": groups},
                    )
                )
    return out
