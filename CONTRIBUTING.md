# Contributing to Academic Editor Pro (formerly Humanizer Academic Pro)

**Developer and maintainer:** Yousef Al Mamari.

## Workflow
1. Branch from the development branch (`dev/v3.0`) with a topic name.
2. Keep each change focused. Use invented or de-identified examples only; never thesis text or participant data.
3. Run `python -m unittest discover -s tests -t .`, `python tools/build.py check` and `python benchmarks/run.py`.
4. Open a pull request: what changed, how it was verified, which language(s) and engines are affected, and any change to rule behaviour or benchmark scores. The maintainer reviews and merges.

## Adding or changing a rule
- Edit the TOML file in `rules/<engine>/`. Required: `id`, `severity` (error/review/style/variant), `category`, `message`, `message_ar` for Arabic rules, `source`, at least one `examples_bad` and one `examples_good` (two of each preferred).
- Use `error` only when the correction is unambiguous in every context the pattern can match; otherwise `review`.
- Never add a vocabulary blacklist of legitimate words.
- Add a benchmark item in `benchmarks/data/` for new behaviour.
- If you change `rules/modes.toml`, run `python tools/build.py modes`.

## Releases
Tags `vMAJOR.MINOR.PATCH`. Move entries from **Unreleased** in `CHANGELOG.md`. Build bundles with `python tools/build.py all`, check the archive contents, and attach them to a draft GitHub release in the private repository. Public release, license choice and DOI minting need the maintainer's explicit approval.
