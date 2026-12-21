# Academic Editor Pro | المحرّر الأكاديمي: report

- Input: `abstract_edited.md`  
- Mode: `integrity-compare`  
- Detected language: `en`  
- Version: 3.0.0rc1

| Severity | Count |
|---|---|
| error | 2 |
| review | 3 |
| style | 0 |
| variant | 0 |

| Line:Col | Severity | Rule | Text | Suggestion | Reason |
|---|---|---|---|---|---|
| 1:1 | error | `INTEGRITY_NUMBER` | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison g |  | number changed: removed {'0.001': 1} added {'0.01': 1} |
| 1:1 | review | `INTEGRITY_VALUE_ORDER` | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison g |  | value_order changed: removed {'order': ['4.1', '0.62', '3.2', '0.71', '58.0', '5.21']} added {'order': ['3.2', '0.71', '4.1', '0.62', '58.0', '5.21']} |
| 1:1 | error | `INTEGRITY_STATISTIC` | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison g |  | statistic changed: removed {'p < .001': 1} added {'p < .01': 1} |
| 1:132 | review | `INTEGRITY_HEDGING` | These gains reflect the longer exposure. |  | hedging changed: removed {'may': 1} added {} |
| 1:173 | review | `INTEGRITY_NEGATION` | Attendance changed (Lee, 2019). |  | negation changed: removed {'not': 1} added {} |

## Integrity comparison

0 of 3 original sentences unchanged; 3 sentences in the edited text.

| # | Change type | Severity | Original | Edited | Removed | Added | Approve? |
|---|---|---|---|---|---|---|---|
| 1 | number | error | The intervention group scored higher (M = 4.10, SD = 0.62) than the comparison group (M = 3.20, SD = 0.71), t(58) = 5.21, p < .001. | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison group (M = 4.10, SD = 0.62), t(58) = 5.21, p < .01. | {"0.001": 1} | {"0.01": 1} | ☐ |
| 2 | value_order | review | The intervention group scored higher (M = 4.10, SD = 0.62) than the comparison group (M = 3.20, SD = 0.71), t(58) = 5.21, p < .001. | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison group (M = 4.10, SD = 0.62), t(58) = 5.21, p < .01. | {"order": ["4.1", "0.62", "3.2", "0.71", "58.0", "5.21"]} | {"order": ["3.2", "0.71", "4.1", "0.62", "58.0", "5.21"]} | ☐ |
| 3 | statistic | error | The intervention group scored higher (M = 4.10, SD = 0.62) than the comparison group (M = 3.20, SD = 0.71), t(58) = 5.21, p < .001. | The intervention group scored higher (M = 3.20, SD = 0.71) than the comparison group (M = 4.10, SD = 0.62), t(58) = 5.21, p < .01. | {"p < .001": 1} | {"p < .01": 1} | ☐ |
| 4 | hedging | review | These gains may reflect the longer exposure. | These gains reflect the longer exposure. | {"may": 1} | {} | ☐ |
| 5 | negation | review | Attendance did not change (Lee, 2019). | Attendance changed (Lee, 2019). | {"not": 1} | {} | ☐ |


## Checks run

- integrity: numbers, statistics, CIs, citations, quotations, URLs/DOIs, tables/figures, terms, negation, hedging, causality, direction, scope, moved values

## Not checked automatically

- Meaning preservation beyond lexical markers (needs the author or a qualified reader).

_Advisory checks only. Not an AI detector, not a complete grammar checker, and not proof of semantic equivalence. Every flag needs a human decision._
