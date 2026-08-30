# Novelty and demand check

Research date: 2026-08-30.

## Observed workflow need

- A current script-coordinator role explicitly includes generating record drafts, pickup/ADR sheets, maintaining script versions, conforming scripts to recorded dialogue, and tracking pickup lines. This is the workflow BoothDiff compiles, not an invented proxy problem.
- Voice-production guidance treats script rewrites, performance pickups, pronunciation corrections, file naming, and version tracking as separate revision work that must be communicated precisely.

## Representative projects inspected

| Project | What it does | Why BoothDiff is different |
|---|---|---|
| [Replik](https://github.com/EdgeTypE/Replik) | Imports dialogue scripts for line-by-line recording and automatic audio filenames | BoothDiff has no recorder; it decides which lines need a new take between approved versions and verifies the returned WAV delivery |
| [Narration Studio](https://github.com/stevenwaterman/narration.studio) | Records and automatically edits narration in a browser | BoothDiff performs deterministic version reconciliation before and after a recording session |
| [Microsoft AI Audio Descriptions](https://github.com/microsoft/ai-audio-descriptions) | Generates and edits AI-assisted accessibility narration, then produces described video | BoothDiff neither generates prose nor edits media; its input is human-approved production dialogue |
| [VTT Editor Pro](https://github.com/RDTvlokip/vtt-editor-pro) | Edits subtitle timing in a browser | BoothDiff has no timeline editor and targets line-ID revision/pickup evidence rather than captions |

## Local portfolio distinction

The workspace already contains caption linting, film shot/take reconciliation, WAV splice checks, localization font coverage, delivery receipt, and many generic diff/audit tools. BoothDiff's unique authority is the relationship between two approved dialogue versions, explicit stable-ID rekeys, actor pickup sheets, and returned PCM WAV completeness. It does not absorb those neighboring responsibilities.

## Decision

Proceed with a narrow, executable CLI. The opportunity is credible because the production task is real and the inspected tools solve recording, generation, editing, or captioning instead of deterministic pickup compilation. Star count cannot be guaranteed; discoverability will come from a clear indie-game/animation workflow, zero runtime dependencies, useful examples, and trustworthy failure behavior.

## Technical sources

- [Python Packaging User Guide: Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [Python 3.13 `wave` documentation](https://docs.python.org/3.13/library/wave.html)
- [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)
