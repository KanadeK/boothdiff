# Contributing

Thanks for improving BoothDiff. Keep changes inside its narrow authority: deterministic dialogue-version reconciliation, delivery-pack views, and technical PCM WAV verification.

## Before opening a change

- Use a public issue for a bug or scoped proposal, unless it is a security report.
- Do not add recording, synthesis, translation, fuzzy rename inference, uploads, or media editing without an accepted design decision.
- Add a failing behavior test before changing logic.
- Preserve `manifest.json` as the only authority; CSV and Markdown remain derived views.

## Development setup

Install [uv](https://docs.astral.sh/uv/), clone the repository, then run:

```console
uv sync --locked --all-groups
uv run --no-sync pytest tests/path_to_test.py -q
uv run --no-sync python scripts/check.py
```

The full gate requires network access only for the vulnerability database. Product tests and runtime operation are offline.

## Pull requests

Keep each pull request focused. Explain the user-visible result, root cause, contract changes, and verification evidence. Update `SPEC.md` or add an ADR before intentionally changing a public format or classification rule.

The gate must pass with no skipped tests and at least 90% branch coverage on supported Python. Do not weaken validation or add fallback behavior merely to make a test pass.

By contributing, you agree that your contribution is licensed under the MIT License.
