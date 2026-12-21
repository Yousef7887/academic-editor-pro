# Platform compatibility | التوافق مع المنصات

One source (SKILL.md, references/, rules/, src/) is packaged for every platform by `python tools/build.py skill`. Statements below separate what was **tested** from what is **documented by the vendor but untested here**.

| Platform | How to use | Status |
|---|---|---|
| Python (local CLI) | `pip install .` then `hap check file.docx`; or without installing: `python scripts/hap.py check file.md` | **Tested** on Linux, Python 3.13 (this build). CI runs Linux, macOS and Windows × Python 3.11-3.13; see the CI badge/run for results. |
| Claude (claude.ai Skills) | Upload `dist/humanizer-academic-pro-3.0.0rc1.zip` (or `.skill`) in Settings > Capabilities > Skills | Bundle **validated** against the Agent Skills specification (name, description, directory match, body length, referenced files). Upload itself not tested from this environment. Code execution must be enabled for the checker to run. |
| Claude Code | Copy `dist/humanizer-academic-pro/` to `~/.claude/skills/` (personal) or `.claude/skills/` (project) | Same bundle; not separately tested. `CLAUDE.md` in the repo guides development work. |
| ChatGPT | OpenAI documents standalone skills in the ChatGPT desktop app and Codex, and skills bundled in plugins on ChatGPT web, desktop and mobile; SKILL.md with `name` and `description` | **Untested.** The same folder layout should load; whether `scripts/` can execute depends on the surface. Without code execution, the instructions and references still work. |
| Codex (CLI / IDE) | Copy the skill folder to the Codex skills directory documented by OpenAI; `AGENTS.md` in the repo guides development | **Untested** here. |
| Windows / macOS / Linux | Standard library only; UTF-8 handled explicitly (stdout reconfigured) | CI matrix covers all three. |

Notes
- The Agent Skills spec requires the `name` to match the folder name: the folder must be `humanizer-academic-pro`.
- Optional `allowed-tools` is not set, because tool names differ between products.
- Per-platform packages are not needed today: all three surfaces read the same SKILL.md format. If a platform later needs metadata (for example OpenAI's optional `agents/openai.yaml`), add it in `tools/build.py` so the source stays single.

Sources: Agent Skills specification (agentskills.io/specification); OpenAI "Build skills" (learn.chatgpt.com/docs/build-skills). Checked 2026-12-17.
