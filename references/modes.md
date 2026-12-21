# Operating modes | أوضاع التشغيل

Generated from `rules/modes.toml` by `tools/build.py modes`. Do not edit by hand.

## Academic Audit Mode | وضع التدقيق الأكاديمي (`--mode audit`) — default

- **Purpose:** Default for research manuscripts: find and explain issues without rewriting.
- **Inputs:** Manuscript or section; optional reference list.
- **Outputs:** Findings table (location, original, suggestion, reason, severity) and a list of checks run and not run.
- **Engines:** arabic, english, academic, statistics, security
- **Rule categories:** all
- **Edit level:** none
- **Limits:** Suggests only. No rewritten manuscript.

## Arabic Language Mode | وضع اللغة العربية (`--mode arabic`)

- **Purpose:** Orthography, grammar heuristics, punctuation and academic register in Modern Standard Arabic.
- **Inputs:** Arabic text.
- **Outputs:** Arabic findings classed as confirmed error, needs review, style preference or accepted variant.
- **Engines:** arabic, security
- **Rule categories:** all
- **Edit level:** minimal
- **Limits:** Unvocalised text: case endings are inferred only in narrow anchored patterns; the rest needs a human reader.

## English Language Mode | وضع اللغة الإنجليزية (`--mode english`)

- **Purpose:** Grammar, agreement, articles, concision, mechanics and spelling consistency in academic English.
- **Inputs:** English text.
- **Outputs:** English findings with severity and suggestions.
- **Engines:** english, security
- **Rule categories:** all
- **Edit level:** minimal
- **Limits:** No vocabulary blacklist; legitimate academic words are never flagged for being common.

## Bilingual Alignment Mode | وضع المواءمة ثنائية اللغة (`--mode bilingual`)

- **Purpose:** Align an Arabic and an English version (e.g., abstracts): numbers, statistics, citations, negation, hedging and scope.
- **Inputs:** Two files: Arabic and English versions of the same content.
- **Outputs:** Integrity comparison of protected values plus language findings for each side.
- **Engines:** arabic, english, statistics, integrity
- **Rule categories:** all
- **Edit level:** none
- **Limits:** Cross-language alignment covers numbers, statistics and citations; meaning equivalence needs a bilingual reader.

## Minimal Editing Mode | وضع التحرير الأدنى (`--mode minimal`)

- **Purpose:** Correct confirmed errors only; leave style alone.
- **Inputs:** Text.
- **Outputs:** Only error-level findings; optional fixed copy via `hap fix` (autofix rules only) with an integrity report.
- **Engines:** arabic, english, statistics
- **Rule categories:** orthography, grammar, statistics, apa
- **Edit level:** minimal
- **Limits:** Applies only rules marked autofix; writes a new file and never overwrites the original.

## Deep Editing Mode | وضع التحرير العميق (`--mode deep`)

- **Purpose:** Line editing for clarity, concision and cohesion with every change logged and justified.
- **Inputs:** Text and, ideally, an author voice profile.
- **Outputs:** All findings plus editorial notes (pattern, repetition, reference clarity); the assistant shows each proposed change as Before / After / Reason, holds substantive changes for the author's approval, and runs `hap compare`.
- **Engines:** arabic, english, academic, statistics, security, editorial
- **Rule categories:** all
- **Edit level:** deep
- **Limits:** Deep edits always require `hap compare` and the author's approval of each substantive change.

## Research Integrity Mode | وضع النزاهة البحثية (`--mode integrity`)

- **Purpose:** Claims, attribution, citations vs. references, residue and placeholders, embedded instructions.
- **Inputs:** Manuscript with reference list.
- **Outputs:** Findings on claims, citations, completeness and security.
- **Engines:** academic, security
- **Rule categories:** claims, citations, completeness, security, apa
- **Edit level:** none
- **Limits:** Cannot verify that a source says what it is cited for; use a source check for that.

## APA 7 Review Mode | وضع مراجعة APA 7 (`--mode apa7`)

- **Purpose:** APA 7 citation mechanics, reference cross-check and statistical formatting.
- **Inputs:** Manuscript with reference list.
- **Outputs:** APA findings with section references.
- **Engines:** academic, statistics
- **Rule categories:** apa, citations, statistics, completeness
- **Edit level:** none
- **Limits:** Does not validate reference entries against databases; institution guides override APA.

## Statistical Consistency Mode | وضع الاتساق الإحصائي (`--mode statistics`)

- **Purpose:** Recompute p from t, F, r, chi-square and z; check ranges, confidence intervals and group sizes.
- **Inputs:** Results section.
- **Outputs:** Inconsistencies with recomputed p ranges.
- **Engines:** statistics
- **Rule categories:** statistics
- **Edit level:** none
- **Limits:** Checks internal consistency of reported numbers only; it does not rerun analyses or judge the choice of test.

## Discussion and Interpretation Mode | وضع المناقشة والتفسير (`--mode discussion`)

- **Purpose:** Strength of inference: causal wording, null results, overgeneralisation, priority claims.
- **Inputs:** Discussion or conclusion section (with methods for design context if possible).
- **Outputs:** Claim findings for the author to weigh against design and evidence.
- **Engines:** academic
- **Rule categories:** claims
- **Edit level:** none
- **Limits:** Heuristic wording checks; the judgement of whether a claim is justified stays with the researcher.

## Editorial Mode | الوضع التحريري (`--mode editorial`)

- **Purpose:** Non-academic copy: language and mechanics only, no research rules.
- **Inputs:** Any prose.
- **Outputs:** Language findings.
- **Engines:** arabic, english, security
- **Rule categories:** orthography, grammar, punctuation, style, mechanics, typography, spelling, security
- **Edit level:** minimal
- **Limits:** Does not impose academic conventions on creative or promotional writing.

## Author Voice Mode | وضع صوت الباحث (`--mode voice`)

- **Purpose:** Optional: compare an edited text with the researcher's local voice profile (Arabic and English kept separate) and add editorial notes on pattern, repetition and reference clarity.
- **Inputs:** Edited text and a profile built with `hap voice build` from the researcher's own samples (`--profile`); optionally the original.
- **Outputs:** Sample sufficiency, style drift indicators (sentence length, hedging, first person, passive, connectors, term preferences) and editorial notes. Nothing is rewritten.
- **Engines:** voice, editorial
- **Rule categories:** all
- **Edit level:** none
- **Limits:** Descriptive indicators; not evidence of authorship or AI use, and not for imitating other writers. No judgement when the samples are insufficient.

## Final Manuscript Review Mode | وضع المراجعة النهائية للمخطوطة (`--mode final`)

- **Purpose:** Pre-submission pass: every engine, plus integrity comparison if the previous version is supplied.
- **Inputs:** Final manuscript; optionally the last approved version (--against).
- **Outputs:** Full report with checks run and not run.
- **Engines:** arabic, english, academic, statistics, security, integrity, editorial
- **Rule categories:** all
- **Edit level:** none
- **Limits:** A clean report is not a guarantee of correctness or acceptance.
