# BoothDiff agent guide

## Stack

- Python 3.11+; runtime code uses only the standard library.
- `uv` owns the development lockfile and environment.
- Source lives under `src/boothdiff`; tests live under `tests`.

## Commands

- Sync: `uv sync --locked --all-groups`
- Focused test: `uv run --no-sync pytest tests/path.py -q`
- Full gate: `uv run --no-sync python scripts/check.py`
- Build: `uv build --no-sources`

## Conventions

- Validate CSV, manifests, paths, and WAV files once at their boundary; internal code trusts typed dataclasses.
- Keep JSON output authoritative and byte-deterministic. CSV and Markdown are human views.
- Public CLI errors go to stderr. Exit 0 is success, 1 is a completed negative result, and 2 is invalid input or an operational error.
- Never execute script text, invoke a shell, contact a service, or overwrite a non-empty output directory.
- Add a failing behavior test before implementation. Run the focused test after each slice and the full gate before release.

## Scope

BoothDiff compiles reviewed dialogue-script changes into pickup/reuse/retire instructions and verifies delivered PCM WAV files. It does not record, synthesize, translate, rewrite, or upload dialogue.
