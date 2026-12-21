# English academic editing guide

Complements the automatic rules in `rules/en/`. (auto) = checked by the tool; (manual) = needs a reader.

## Classify before correcting

error = confirmed rule violation; review = depends on context; style = acceptable but improvable; variant = accepted alternative (keep consistent). Never flag legitimate academic vocabulary (robust, significant, framework, enhance, delve, comprehensive) for being common in generated text.

## Grammar

- Subject-verb agreement (auto for common academic subjects; manual for compound subjects and long noun phrases). "Each of the ... was".
- Articles follow sound: a university, an hour, an SD, a one-way ANOVA (auto, review).
- Tense and aspect (manual): past for completed procedures and specific results; present for interpretation, established knowledge and what a table shows; present perfect for literature still current. Follow the journal.
- Count and noncount nouns: fewer participants, less time; number of participants, amount of time (auto, style).
- Prepositions and collocations (manual): differ from, consistent with, associated with, in line with.
- Parallelism and sentence boundaries (manual).
- Pronoun reference: avoid bare "This shows" when the antecedent is unclear (auto, style).

## Register and concision

- Wordy phrases: in order to, due to the fact that, it should be noted that (auto, style). Shorten only when no qualification is lost.
- Contractions are uncommon in formal prose (auto, style).
- First person and active voice are acceptable in APA 7 (sec. 4.16); do not ban the passive, which is appropriate when the actor is unimportant.

## Hedging and epistemic modality (manual, guarded by the Integrity Guard)

Match certainty to the design: "was associated with" for correlational evidence; "suggests" or "may" for interpretations; "caused" only for designs that support causal inference. Never strengthen or weaken a claim for style. The Integrity Guard reports added or removed hedges, negation, causal words, scope quantifiers and direction words.

## Spelling and mechanics

- One convention per document. APA uses American spelling; journals may require British (auto: mixed spelling is a variant flag).
- Spell out a number that begins a sentence (auto, style), APA 7 sec. 6.33.
- Serial (Oxford) comma is APA style (manual).
- "data" is plural in APA (auto, variant).

## Translation accuracy (manual)

Translate meaning, not word order. Keep constructs, group labels, instrument names, numbers, negation and modality identical across languages. Use `hap bilingual` to compare protected values between Arabic and English versions.

## Illustrative examples (invented)

- "The results shows a difference." → "show" (error)
- "The study used a robust estimator." → keep (legitimate term)
- "No statistically significant difference was detected." → keep; never "the groups were equivalent" (review)
- "The intervention proved effective for everyone." → query evidence and scope (review)
