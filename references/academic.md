# Research review guide | APA 7 and JARS-informed

Advisory checklist; it does not replace the institution's manual or methodological expertise. (auto) marks what `hap` checks.

## 1. Study frame
- Topic and context stated precisely; key terms defined operationally.

## 2. Problem and gap
- The problem is specific and evidenced; the gap is supported by cited literature, not asserted. Priority claims ("first study") need a documented search (auto: CLAIM_FIRST_EVER).

## 3. Aims, questions, hypotheses
- Aligned with each other, with the design and with the analyses actually run. Directional hypotheses match one- or two-tailed tests.

## 4. Theory and literature
- Synthesis by argument, not study-by-study listing. Separate what sources found from the author's interpretation. Every claim attributed (auto: CLAIM_VAGUE_ATTRIBUTION). Citations match the reference list (auto: CITATION_NOT_IN_REFERENCES, CITATION_YEAR_MISMATCH, REFERENCE_NOT_CITED).

## 5. Method and design
- Design named and justified; assignment, setting, intervention dose and fidelity; ethics approval and consent described only as they actually occurred. Do not imply a no-treatment control when both groups received an intervention.

## 6. Population and sample
- Population, sampling, inclusion and exclusion, attrition; group sizes add up (auto: STAT_N_SUM_MISMATCH, review).

## 7. Instruments, validity and reliability
- Source, adaptation and translation of instruments; validity evidence; reliability coefficients with type (alpha, omega, ICC model) and sample. alpha, ICC, r cannot exceed 1 (auto).

## 8. Statistical analysis
- Assumptions, handling of missing data, corrections, software. See `statistics.md`.

## 9. Results
- Report descriptive statistics, test statistic, df, exact p (p < .001 when smaller), effect sizes and confidence intervals. Recompute consistency (auto: STATCHECK_*). Distinguish pretest, posttest, change and adjusted means. Never infer equivalence from non-significance (auto: CLAIM_EQUIVALENCE_FROM_NULL, CLAIM_SIGNIFICANCE_MISMATCH).

## 10. Discussion and interpretation
- Answer each question; compare with verified sources; separate explanation from evidence; acknowledge limitations and alternatives; no spin; no causal language beyond the design (auto: CLAIM_CAUSAL_IN_CORRELATIONAL); no generalisation beyond sample.

## 11. Conclusions and recommendations
- Follow from the results; recommendations proportionate to evidence.

## 12. Abstracts (Arabic and English)
- Same design, sample, measures, results and conclusions as the final chapters; paired abstracts carry identical numbers (auto: `hap bilingual`).

## APA 7 mechanics (auto where noted)
- Author-date citations with comma (auto), "&" inside parentheses and "and" in narrative citations (auto), "et al." (auto), page or paragraph locators for direct quotations.
- Reference entries: do not guess metadata; DOI as https URL where available. Respect institutional adaptations for Arabic references.
- Numbers and statistics: italic symbols, no leading zero for values that cannot exceed 1 (auto), p = .000 is impossible (auto), exact p preferred (auto, variant).
- Tables and figures numbered in order of first mention; the Integrity Guard flags changed table/figure references.
- Bias-free language; transparent disclosure of AI assistance as the actual institution or journal requires (COPE: AI tools cannot be authors; disclose their use).

## Optional study profile
When the author supplies them, lock the exact title, group names, sample sizes, dates, instrument labels and approved analysis plan, and pass them as protected terms (`--terms`). Keep participant identifiers anonymised. Never store study data in the repository.
