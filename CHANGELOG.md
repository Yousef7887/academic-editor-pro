# Changelog

All notable changes are recorded here. Versions follow `MAJOR.MINOR.PATCH`.

## Unreleased

### Changed
- Display name is now **Academic Editor Pro | المحرّر الأكاديمي** (formerly Humanizer Academic Pro) in the READMEs, SKILL.md title, CLI help and report headings. The repository name, package `humanizer_academic`, skill id `humanizer-academic-pro`, import path and `hap` commands are unchanged so that existing installs keep working.
- Author Voice | صوت الباحث (`hap voice`): profiles Arabic and English samples separately (profile format 2; format 1 still loads), compares an edited text only with its own language, and reports a sufficiency level (insufficient / limited / adequate). With insufficient samples, or an edited text under 80 words, it states that it cannot judge and reports no drift. File names and free text are no longer stored: `--note` is replaced by the `--own-writing` flag (stored as true/false), and version-1 profiles are redacted when shown or saved. `hap check --profile` applies `--disable`, `--min-severity` and the mode filters to voice indicators. New `--lang` for `build`, `voice show` prints a summary, `voice check` adds editorial notes (`--no-notes` to omit), and `hap check --profile` adds voice indicators to a full report.
- Deep editing instructions in SKILL.md: every change as Before / After / Reason, substantive changes held for the researcher's approval, no invented examples or evidence, protected values untouched, Integrity Guard (`hap compare`) after every edit.

### Added
- Editorial notes engine (`EDIT_PATTERN_SHIFT`, `EDIT_SELF_REFERENCE_MIXED`, `EDIT_REPEATED_OPENER`, `EDIT_REPEATED_WORD`, `EDIT_UNCLEAR_REFERENCE`) in the `deep`, `voice` and `final` modes. Notes only (style severity, no suggestions, never applied by `fix`), each stating that it is not evidence of AI use. The default `audit` mode is unchanged.
- Tests with synthetic texts only: `tests/test_editorial.py` and an expanded `tests/test_voice.py` (unchanged text, insufficient sample, Arabic and English profiles, a clarity edit that keeps meaning, and changed number and dropped negation flagged by the Integrity Guard in both languages).
- `.gitignore` covers `voice*.json`, `*.voice.json`, `samples/` and `author-samples/`.

### Fixed
- `AR_SAWFA_LAN` suggestions keep the attached connector: وسوف لن → ولن, فسوف لن → فلن (previously both suggested لن). Suggestion only: detection, severity and `fix` are unchanged.

## 3.0.0rc1 — 2026-12-17 (publication candidate, private)

Rebuilt as a modular, tested project. v2.0 is preserved unchanged on `main` and on branch `archive/v2.0` (commit `b0e7cf5`).

### Added
- Python package `humanizer_academic` (standard library only) with the `hap` CLI: `check`, `compare`, `bilingual`, `fix`, `voice`, `rules`, `modes`.
- Central declarative rules in `rules/` (65 rules: Arabic 29, English 17, academic 10, statistics 7, common 2), each with Arabic and English messages, source and executable positive/negative examples.
- Four-level severity: error, review, style, variant.
- Arabic engine: taa marbuta, alif maqsura, common misspellings, hamza variants, case after kana/inna/prepositions, the five verbs, sawfa lan, kullama, number-gender, punctuation, tatweel, digit consistency.
- English engine: agreement, articles, fewer/less, wordiness, vague This, contractions, sentence-initial numbers, US/UK spelling consistency.
- Academic Research Engine: citation/reference cross-check (Arabic and English), causal wording in correlational designs, significance wording vs p.
- Statistical Consistency Engine: recomputed p for t, F, r, chi-square, z with rounding and tails; CI and group-size checks.
- Academic Integrity Guard: sentence alignment; protected values, terms, negation, hedging, causality, direction, scope, swapped and moved values; format-only changes separated from value changes.
- Author Voice Profile (local, aggregate-only, deletable).
- Bilingual Alignment Mode, 13 operating modes defined in `rules/modes.toml`.
- DOCX input (stdlib), optional PDF input, JSON/Markdown/HTML reports.
- Security checks for embedded instructions, bidi and invisible characters.
- 100+ tests, bilingual benchmark, v2-vs-v3 comparison, GitHub Actions on Linux/macOS/Windows.
- Documentation: audit of v2, architecture, security/privacy/IP, licensing options, platforms, validation protocol, limitations; Arabic README.

### Changed
- Skill renamed `humanizer-pro` → `humanizer-academic-pro` (must match the folder name under the Agent Skills specification).
- Masking uses a neutral placeholder; quotations and citations followed by punctuation no longer raise false errors (v2 defect).
- Ambiguous hamza words (اعداد → إعداد/أعداد) are review items with two suggestions.

### Removed
- `scripts/scrub.py` (available on branch `archive/v2.0`); its 13 tested behaviours are re-expressed in `tests/test_regression_v2.py`.
- Study-specific profile text and institution-specific references from the guides.

## 2.0.0

- Imported the Humanizer Pro 2.0 bilingual academic editing skill, its four reference guides, the local editorial linter, and its 13 regression tests.
