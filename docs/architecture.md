# Architecture and development plan | البنية وخطة التطوير

## Layout

```
humanizer-academic-pro/
├── SKILL.md                 Agent Skill instructions (single source for every platform bundle)
├── references/              Guides loaded on demand by the assistant (arabic, english, academic, statistics, standards, modes, sources)
├── rules/                   Declarative rules (TOML), one folder per engine, plus modes.toml
│   ├── ar/  en/  academic/  statistics/  common/
│   └── modes.toml
├── src/humanizer_academic/  Python package (standard library only)
│   ├── text.py              normalisation, sentences, protected spans, regions, offset-stable masking
│   ├── rules.py             TOML loader and regex runner
│   ├── engines/
│   │   ├── arabic.py        Arabic Language Engine (programmatic checks)
│   │   ├── english.py       English Language Engine (spelling-convention consistency)
│   │   ├── academic.py      Academic Research Engine (citations vs references, causal/significance wording)
│   │   ├── statistics.py    Statistical Consistency Engine (recomputed p, CI, group sizes)
│   │   ├── integrity.py     Academic Integrity Guard (original vs edited)
│   │   ├── voice.py         Author Voice | صوت الباحث (local, aggregate-only, per language, sufficiency levels)
│   │   ├── editorial.py     editorial notes: pattern, repetition, reference clarity (notes only)
│   │   └── security.py      embedded instructions, hidden and bidi characters
│   ├── distributions.py     t, F, chi-square, z tail probabilities
│   ├── io.py                TXT/MD, DOCX (stdlib), PDF (optional pypdf)
│   ├── api.py               analyze / compare / bilingual / fix / modes
│   ├── report.py            text, JSON, Markdown, HTML (no scripts, CSP)
│   └── cli.py               `hap` command
├── scripts/hap.py           launcher used in the repository and inside the skill bundle
├── tests/                   unit, integration, regression, security, scale tests
├── benchmarks/              bilingual items, scorer, v2-vs-v3 comparison, results
├── tools/build.py           regenerate mode tables, validate SKILL.md, build .skill/.zip
├── docs/                    reports, plans, policies
└── .github/workflows/ci.yml tests on Linux, macOS, Windows × Python 3.11-3.13
```

Changes from the structure proposed in the brief, and why:
- `rules/statistics/` and `rules/common/` were added beside `rules/academic/` so each folder maps to one engine and a mode can switch an engine off cleanly.
- `scripts/hap.py` replaces `scripts/scrub.py`; the v2 scanner remains available on branch `archive/v2.0` (commit `b0e7cf5`).
- `tools/` holds build tooling that must not ship inside the skill.

## Design principles

1. **Deterministic versus semantic.** Everything in `src/` is deterministic and testable. Semantic judgement (is the meaning the same? is this claim justified?) is left to the assistant following `SKILL.md` and to the author. Reports always list what was not checked.
2. **One source of rules.** CLI, Python API and every skill bundle read the same `rules/` folder. Each rule carries positive and negative examples that the test-suite executes.
3. **Severity taxonomy.** error (confirmed), review (needs a human decision), style (preference), variant (accepted alternative).
4. **Offset-stable masking.** Protected spans are replaced by a private-use character, never by spaces, so masking cannot create false punctuation or spacing errors (the main v2 false-positive source).
5. **No silent edits.** The CLI never rewrites in place. `fix` writes a new file, applies only unambiguous autofix rules, and runs the Integrity Guard on its own output.
6. **Light and offline.** No runtime dependencies; PDF is optional; no network or subprocess imports in the package (enforced by a test).

## Linguistic plan

- Arabic: extend word lists only with forms whose correction is unambiguous; keep morphology-dependent cases as review. Next: past-tense wasl verbs (اعتمد، استخدم), أن/إن after verbs of saying, number-gender beyond 3-10, verb-subject agreement with a fronted verb, lexicon-backed taa marbuta. A morphological analyser (e.g., CAMeL Tools) could be an optional plug-in, declared and off by default.
- English: compound-subject agreement, there/their/they're, article before acronyms by pronunciation table, tense-by-section advisories.
- Every new rule needs: message in both languages, source, at least two positive and two negative examples, and a benchmark item.

## Scientific plan

- Statistical engine: add Welch t (non-integer df already parsed), ANOVA effect-size consistency (η² from F and df), Cohen's d from t and n, reporting of one-tailed tests via hypotheses.
- Research engine: checklist completeness assistant for JARS-Quant/Qual/Mixed, PRISMA 2020 and CONSORT 2025 (manual confirmation, not automatic grading).
- Validation: the expert-review protocol in `validation-protocol.md`.
