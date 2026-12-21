# Academic Editor Pro | المحرّر الأكاديمي

*Formerly known as Humanizer Academic Pro.* The repository, the Python package (`humanizer_academic`), the skill id (`humanizer-academic-pro`) and the `hap` command keep their names for now, so existing installs keep working.

**Local, advisory review of Arabic and English academic writing**: language, APA 7, statistical consistency, research integrity and author voice.

Maintainer: **Yousef Al Mamari** · Version **3.0.0rc1** (public preview, not independently validated) · [العربية](README.ar.md)

> Academic Editor Pro improves linguistic quality, academic precision, author voice, research integrity and responsible AI-assisted editing. It is **not** an AI detector, does not estimate "AI percentages", and is not designed to evade Turnitin or any other detection system.

## What it does

| Engine | Checks |
|---|---|
| Arabic Language Engine | hamzat al-wasl / al-qat', taa marbuta, alif maqsura, common misspellings, case after kana / inna / prepositions, the five verbs, sawfa lan, kullama, number-gender (3-10), punctuation, tatweel, digit-system consistency, debated usages marked as accepted variants |
| English Language Engine | agreement, articles, could of, fewer/less, wordiness, vague "This", contractions, numbers starting sentences, US/UK spelling consistency |
| Academic Research Engine | APA 7 citation mechanics, in-text citations vs reference list (Arabic and English), causal wording in correlational designs, significance wording vs p, vague attribution, priority claims, placeholders, tool residue |
| Statistical Consistency Engine | recomputes p from t, F, r, χ², z (rounding-aware, one-tailed aware), p/r ranges, p = .000, leading zeros, CI excluding its estimate, group sizes vs N |
| Academic Integrity Guard | original vs edited: numbers, statistics, CIs, citations, quotations, URLs/DOIs, tables/figures, protected terms, negation, hedging, causality, direction, scope, swapped and moved values |
| Author Voice \| صوت الباحث | optional local profile from samples of the researcher's own writing, Arabic and English kept separate; aggregate metrics only; says when samples are too few to judge |
| Editorial notes | pattern consistency, repetition and clarity of reference (modes `deep`, `voice`, `final`); notes only, never rewrites, never evidence of AI use |
| Security | embedded instructions (prompt injection), hidden and bidirectional control characters |

Every finding has a severity: **error** (confirmed), **review** (needs a human decision), **style** (preference), **variant** (accepted alternative).

## Install

Python 3.11+; no runtime dependencies.

```bash
pip install .            # provides the `hap` command
pip install ".[pdf]"     # optional PDF input via pypdf
# or run without installing:
python scripts/hap.py --help
```

## Use

```bash
hap check chapter.docx                        # Academic Audit (default mode)
hap check chapter.md --mode arabic --arabic   # Arabic mode, Arabic explanations
hap check results.md --mode statistics        # recompute p values
hap check paper.md --format html --out report.html
hap compare original.md edited.md --terms terms.txt --format md   # Integrity Guard
hap bilingual abstract_ar.md abstract_en.md   # numbers/statistics/citations across languages
hap fix draft.md -o draft.fixed.md            # unambiguous spelling fixes into a NEW file + integrity check
hap voice build my_paper1.txt my_paper2.txt --profile voice.json   # optional; your own writing only
hap voice show --profile voice.json                                 # what is stored (aggregate numbers only)
hap voice check edited.md --profile voice.json --original draft.md  # drift + editorial notes
hap check edited.md --mode voice --profile voice.json               # the same inside a full report
hap voice delete --profile voice.json
hap modes                                     # 13 modes
hap rules                                     # 65 declarative rules
```

Options: `--lang auto|ar|en`, `--exclude references,code,blockquotes,tables,headings,quotes`, `--include`, `--enable/--disable RULE_IDS`, `--min-severity`, `--against previous.md`, `--format text|json|md|html`.

Exit codes: 0 no errors and nothing needing approval; 1 errors or integrity changes needing approval; 2 usage/input error.

Python API:

```python
from humanizer_academic.api import analyze, compare
report = analyze(text, mode="audit")
for f in report.findings:
    print(f.line, f.severity.value, f.rule_id, f.suggestions)
```

## Author Voice | صوت الباحث

Optional. Build a profile only from samples of your own writing that you choose. Arabic and English samples are profiled separately (a mixed sample is skipped; pass `--lang` to force one language), and an edited text is compared only with the profile for its language. Everything runs locally with no network. The profile JSON keeps aggregate style metrics, plus counts for marker words from a built-in list (connectors, term pairs) when they occur in the samples. It keeps no sentences, no file names and no free text: `--own-writing` is stored as true/false, and older profiles are redacted when shown or saved. `hap voice show` prints exactly what the file holds. Keep profiles and samples out of Git (`.gitignore` covers `voice*.json`, `*.profile.json`, `samples/`, `private/`).

Each language gets a sufficiency level: **insufficient** (under 300 words or 15 sentences: the tool says it cannot judge and reports no drift), **limited** (indicators marked tentative) or **adequate** (1,000+ words from 2+ texts). An edited text under 80 words is not judged either. Indicators describe style; they are not evidence of authorship or of AI use.

## Use as an AI skill

`python tools/build.py skill` builds `dist/humanizer-academic-pro/` and `.zip`/`.skill` bundles that follow the Agent Skills specification. See [docs/platforms.md](docs/platforms.md) for Claude, Claude Code, ChatGPT and Codex, including what was and was not tested.

## Evidence

- Tests: `python -m unittest discover -s tests -t .`.
- Benchmark: `python benchmarks/run.py`. Author-written items; this is software testing, not expert validation.
- v2 vs v3: `python benchmarks/compare_v2.py`.
- Proposed expert validation: [docs/validation-protocol.md](docs/validation-protocol.md).

## Documents


## Status, license, citation


Developed by Yousef Al Mamari with assistance from ChatGPT (OpenAI) and Claude (Anthropic); see [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md).

## License

Code and rules: [Apache-2.0](LICENSE). Original documentation in `docs/` and `references/`: [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Third-party material is excluded. This preview has not been independently validated.
