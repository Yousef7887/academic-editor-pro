# Academic Editor Pro | المحرّر الأكاديمي: report

- Input: `sample_ar.md`  
- Mode: `audit`  
- Detected language: `ar`  
- Version: 3.0.0rc1

| Severity | Count |
|---|---|
| error | 5 |
| review | 5 |
| style | 1 |
| variant | 0 |

| Line:Col | Severity | Rule | Text | Suggestion | Reason |
|---|---|---|---|---|---|
| 3:14 | error | `AR_HAMZA_QATA` | الى | إلى | يبدو أن همزة القطع سقطت من أول الكلمة. همزة القطع تُكتب في مصدر الفعل الرباعي المهموز (إفعال) وفي الأسماء والحروف المبدوءة بهمزة أصلية. |
| 3:84 | error | `AR_HAMZA_WASL` | إستخدام | استخدام | الكلمة مبدوءة بهمزة وصل فلا تُرسم عليها همزة: مصادر الخماسي والسداسي (افتعال، انفعال، استفعال) والأسماء العشرة مثل اسم وابن واثنين وامرأة. |
| 3:120 | error | `AR_TAA_MARBUTA_DEFINITE` | العينه | العينة | الاسم المعرّف بـ«ال» لا تتصل به هاء الضمير، فالأرجح أن المقصود تاء مربوطة (ة). |
| 5:35 | error | `AR_HAMZA_QATA` | احصائية | إحصائية | يبدو أن همزة القطع سقطت من أول الكلمة. همزة القطع تُكتب في مصدر الفعل الرباعي المهموز (إفعال) وفي الأسماء والحروف المبدوءة بهمزة أصلية. |
| 5:97 | review | `AR_KANA_NOUN_CASE` | كان المتدربين |  | اسم «كان» وأخواتها مرفوع؛ فجمع المذكر السالم يُرفع بالواو والمثنى بالألف (كان المتدربون، كانت المجموعتان). |
| 5:126 | review | `AR_VERB_FIVE_FORMS` | لم يستطيعون |  | الأفعال الخمسة تُجزم أو تُنصب بحذف النون بعد لم ولن وأن وكي وحتى (لم يستطيعوا، لن يتمكنوا). |
| 5:159 | error | `AR_SAWFA_LAN` | وسوف لن | ولن | لا يجتمع «سوف» و«لن»؛ يُنفى المستقبل بـ«لن» وحدها (لن يؤثر). |
| 7:1 | style | `AR_FILLER_OPENING` | مما لا شك فيه |  | عبارة إنشائية؛ راجع حاجة السياق إليها، فهي ليست خطأً بذاتها. |
| 7:37 | review | `CLAIM_VAGUE_ATTRIBUTION` | أكدت جميع الدراسات |  | إحالة عامة إلى «الدراسات» أو «الخبراء» دون مصدر؛ اذكر الدليل. |
| 7:63 | review | `CITATION_YEAR_MISMATCH` | (الحربي، 2019) |  | سنة النشر في الاستشهاد لا تطابق سنة المرجع نفسه في قائمة المراجع. |
| 11:1 | review | `REFERENCE_NOT_CITED` | الحربي، سارة. (2018). عنوان مختلق. مجلة البحوث التربوية، 2(1)، 5-20. |  | مرجع في القائمة لا يظهر له استشهاد في المتن (تحقق يدويًا، فقد يُستشهد به بصيغة غير قياسية). |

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

- Citation cross-check: 1 in-text citation(s), 1 reference entr(y/ies); matched on first author surname + year.
- Excluded from language rules: blockquotes, code, references. Quotations, citations, statistics, URLs and DOIs are always protected.

_Advisory checks only. Not an AI detector, not a complete grammar checker, and not proof of semantic equivalence. Every flag needs a human decision._
