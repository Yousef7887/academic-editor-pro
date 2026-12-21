# Known limitations and untested features | المشكلات المتبقية والخصائص غير المختبرة

## Not implemented (stated plainly)

- No full Arabic i'rab parser. Case checks run only in narrow anchored patterns (after كان/إنّ/prepositions, the five verbs). Most agreement errors (verb-subject, adjective-noun, broken plurals) are not detected.
- Arabic gaps found by the benchmark: past-tense wasl verbs (إعتمد), أن written ان, hamza-less words outside the lists (اربعة).
- English gaps: compound-subject agreement, their/there/they're, "an" before consonant-sounding vowels (an university).
- Integrity Guard gaps: changes in intensity (significant → highly significant), swapped agents (teachers → students), synonyms that change meaning. These need a human reader.
- Bilingual mode compares protected values at document level; it does not align sentences across languages.
- No reading of DOCX footnotes, endnotes, comments, headers, text boxes. No OCR for scanned PDFs.
- No validation of reference entries against databases (Crossref, DOI resolution) — by design, because it would require sending data over the network.
- No checklist-completeness scoring for JARS/PRISMA/CONSORT/STROBE; the guides support manual checks.
- No GUI.

## Implemented but with known false positives

- `AR_ALIF_MAQSURA_AMBIGUOUS` flags the name علي (review severity).
- `COMMON_UNBALANCED_PAIR` flags list items like "1)" (review).
- `EN_ARTICLE_A_VOWEL` may miss or misjudge words whose pronunciation differs from spelling beyond the exception list.
- `CLAIM_CAUSAL_IN_CORRELATIONAL` relies on design words in the same document; a correlational chapter checked alone without its method section will not trigger it, and an experiment that also mentions "correlation" disables it.

## Author Voice and editorial notes

- Sufficiency thresholds (300 words / 15 sentences minimum; 1,000 words from 2 texts for "adequate"; 80 words for an edited text) are practical defaults, not empirically validated cut-offs.
- Voice indicators are surface statistics (sentence length, hedging, first person, passive, a fixed connector list, term pairs). They cannot capture argument structure, rhythm or word choice beyond those lists.
- Editorial notes are heuristics: `EDIT_UNCLEAR_REFERENCE` looks only at a demonstrative opening a sentence; `EDIT_REPEATED_WORD` cannot tell a technical term from avoidable repetition; `EDIT_PATTERN_SHIFT` needs four or more paragraphs. They are notes for the researcher, never corrections and never evidence of AI use.
- Arabic repetition counts exact word forms after removing diacritics; clitic variants (والدراسة / الدراسة) are counted separately.

## Untested here

- Uploading the skill to claude.ai, loading it in Claude Code, ChatGPT or Codex (the bundle is validated against the specification only).
- PDF extraction quality (pypdf available but output depends on the file).
- macOS and Windows runs: covered by the CI matrix; see the latest Actions run for the result.
- Very large DOCX files (> 50 MB).

## Measurement limits

- Benchmark items were written by the same team that wrote the rules; some items were added after rules existed and one comparative word list (better/worse) was extended after the first benchmark run. Scores are optimistic and are software-regression evidence, not scientific validation.
- Correction accuracy is measured only for 8 items with a gold fix; readability and expert agreement are not measured.
