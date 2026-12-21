# Statistical consistency guide

## What the engine recomputes (auto)

| Report pattern | Recomputed | Notes |
|---|---|---|
| `t(df) = x, p ...` / `ت(df) = x، p ...` | two-tailed p from Student's t | one-tailed if the sentence says one-tailed/one-sided/أحادي الذيل |
| `F(df1, df2) = x, p ...` / `ف(...)` | upper-tail p from F | |
| `r(df) = x, p ...` | via t = r·sqrt(df / (1 − r²)) | |
| `χ2(df[, N = n]) = x, p ...` | upper-tail chi-square | also `chi2`, `X2`, `كا2` |
| `z = x, p ...` | two-tailed normal | |

Rounding is respected: a reported t = 2.20 may be anything in [2.195, 2.205), and p = .04 anything in [.035, .045). A report is *inconsistent* only if no rounding reconciles the two. It is a *decision error* (severity error) if, in addition, the reported and recomputed p fall on opposite sides of .05.

Other checks: p values outside [0, 1], p = .000, |r| > 1, negative SD, percentages above 100, a point estimate outside its own CI, group sizes that do not add up to N (review: attrition and subgroups are legitimate).

Accuracy of the tail functions: checked against SciPy (maximum absolute difference about 2e-13 on a grid of t, F and chi-square values) and against published critical values in `tests/test_statistics.py`.

## What it does not do

- It does not judge whether the test was appropriate, whether assumptions hold, or whether df match the design (e.g., N − 1 for paired t, N − 2 for independent t). Check those by hand.
- It does not read tables. Statistics inside tables are protected from language rules but not recomputed unless written in-line.
- It does not detect selective reporting, p-hacking or HARKing.

## Reporting reminders (APA 7, ch. 6)

- Exact p to two or three decimals; p < .001 for smaller values.
- Effect sizes (d, g, η², r) with confidence intervals where possible; name the effect size.
- Reliability: name the coefficient (α, ω, ICC model and type) and the sample it was computed on.
- Distinguish statistical significance from practical importance; non-significance is not equivalence (use an equivalence test such as TOST if equivalence is the claim).
