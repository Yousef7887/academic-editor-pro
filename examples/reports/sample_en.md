# Academic Editor Pro | المحرّر الأكاديمي: report

- Input: `sample_en.md`  
- Mode: `audit`  
- Detected language: `en`  
- Version: 3.0.0rc1

| Severity | Count |
|---|---|
| error | 4 |
| review | 4 |
| style | 1 |
| variant | 1 |

| Line:Col | Severity | Rule | Text | Suggestion | Reason |
|---|---|---|---|---|---|
| 3:49 | error | `EN_AGREEMENT_PLURAL_SUBJECT` | The results shows |  | Plural subject with a singular verb. |
| 3:81 | review | `CLAIM_CAUSAL_IN_CORRELATIONAL` | caused |  | Causal wording in a manuscript that describes a correlational/descriptive design. |
| 3:97 | error | `STATCHECK_DECISION_ERROR` | r(118) = .32, p = .21 |  | Reported p (= .21) is inconsistent with r = .32 (recomputed 2-tailed p between 0.0003 and 0.0005). Check the statistic, degrees of freedom, p value and tails against the output. |
| 3:120 | variant | `EN_DATA_SINGULAR` | The data is |  | APA treats 'data' as plural ('data are'); singular use is common elsewhere. Keep one usage. |
| 5:7 | error | `APA_ET_AL_PERIOD` | et al | et al. | 'et al.' needs a period after 'al' and none after 'et'. |
| 5:47 | review | `CITATION_YEAR_MISMATCH` | (Lee 2019) |  | 'Lee (2019)' is cited, but the reference list has this author with a different year. |
| 5:47 | style | `APA_CITATION_NO_COMMA` | (Lee 2019) |  | Parenthetical citations separate author and year with a comma. |
| 5:59 | review | `CLAIM_VAGUE_ATTRIBUTION` | Studies have shown |  | Unattributed consensus; name the evidence. |
| 5:120 | error | `STAT_CI_EXCLUDES_ESTIMATE` | M = 3.40, 95% CI [3.50, 3.90] |  | The point estimate lies outside its own confidence interval. |
| 9:1 | review | `REFERENCE_NOT_CITED` | Lee, K. (2018). An invented title. Journal of Examples, 2(1), 1-5. |  | Reference 'Lee (2018)' does not appear to be cited in the text. |

## Checks run

- academic
- arabic
- common
- english
- security
- statistics
- 65 declarative rules

## Not checked automatically

- Meaning preservation beyond lexical markers (needs the author or a qualified reader).
- Whether cited sources support the claims citing them (needs the sources).
- Full i'rab (case analysis) of unvocalised Arabic and full English parsing.
- Appropriateness of the research design and statistical tests.
- Formatting of the final DOCX/PDF (fonts, RTL layout, tables) - check visually.

## Notes

- Citation cross-check: 2 in-text citation(s), 2 reference entr(y/ies); matched on first author surname + year.
- Excluded from language rules: blockquotes, code, references. Quotations, citations, statistics, URLs and DOIs are always protected.

_Advisory checks only. Not an AI detector, not a complete grammar checker, and not proof of semantic equivalence. Every flag needs a human decision._
