# Roadmap and expert validation protocol | خطة التطوير المستقبلية وبروتوكول التحكيم العلمي

## Part A. Validation protocol (proposed, not yet conducted)

The current benchmark is a software test on author-written items. Before describing the tool as validated, run an independent study.

### A1. Panel
- 3 specialists in Arabic grammar and orthography (at least one with editorial experience at an Arabic academic journal).
- 2 editors of academic English.
- 2 research-methods / educational statistics specialists.
- None involved in writing the rules.

### A2. Corpus
- 60 Arabic and 40 English passages (150-400 words) from published, openly licensed theses and articles or from consenting authors, de-identified; stratified by section (introduction, method, results, discussion, abstract).
- 20 paired Arabic-English abstracts.
- 30 original/edited pairs created by independent editors, half meaning-preserving, half with seeded substantive changes.
- Store with documented consent and license; never include participant data.

### A3. Procedure
1. Experts annotate each passage independently (error type, span, severity using the four-level taxonomy), blind to tool output.
2. Adjudication meeting produces a gold standard; record disagreements.
3. Run the frozen tool version; compute metrics against gold.
4. Experts rate each tool suggestion: correct / acceptable / wrong / harmful.

### A4. Metrics
| Metric | Definition |
|---|---|
| Precision, Recall, F1 | per engine, per language, per severity, span-level |
| Correction accuracy | share of suggestions rated correct or acceptable |
| Harmful-suggestion rate | share rated harmful (target < 1%) |
| Meaning preservation | for edited pairs, agreement between Integrity Guard and experts on whether meaning changed |
| Citation preservation | protected-change detection recall on seeded pairs |
| Statistical consistency | agreement with an independent statcheck run and with manual recomputation |
| Expert agreement | Krippendorff's alpha (nominal) among annotators before adjudication |
| Readability | optional: expert rating of edited passages on a 5-point scale |

### A5. Reporting
Pre-register the protocol (e.g., OSF), publish the annotated corpus where licenses allow, report all metrics with 95% CIs, and archive the evaluated version on Zenodo with its DOI.

## Part B. Roadmap

| Version | Content |
|---|---|
| 3.0.0rc1 (this) | Modular engines, central rules, Integrity Guard, statistics engine, voice profile, 13 modes, CI, skill bundle |
| 3.0.0 | After devil's-advocate review: fixes, license decision, provenance confirmation, private release |
| 3.1 | Arabic: past-tense wasl verbs, أن/إن, broader number agreement, fronted-verb agreement; English: compound subjects, their/there; checklist assistant for JARS/PRISMA/CONSORT |
| 3.2 | Optional morphological analyser plug-in (declared, off by default); DOCX comments/footnotes reading; table-aware statistics |
| 4.0 | Results of the expert validation; public release if approved; Zenodo DOI; citation in methods sections |

## Part C. Publication path
1. Keep the repository private until the maintainer approves.
2. Choose a license (`licensing.md`).
3. Connect Zenodo to GitHub and create a release to mint a DOI; add the DOI to `CITATION.cff` only after it exists.
4. Describe the tool as "validated" only after Part A is completed and reported.
