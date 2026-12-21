# BoothDiff

[![CI](https://github.com/KanadeK/boothdiff/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/boothdiff/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

Turn two approved dialogue scripts into actor-ready pickup sheets, then prove the returned WAV delivery is complete and technically consistent.

BoothDiff is an offline, deterministic command-line tool for indie games, animation, dubbing, and narration teams. It does not record, synthesize, translate, upload, or guess renamed line IDs. Its job is narrower: make dialogue revisions and returned audio auditable.

## Why this exists

A text diff can show changed cells, but it cannot safely answer production questions:

- Does a wording, actor, direction, pronunciation, or locale change require a new take?
- Was a stable line ID deliberately renamed, and can its existing audio be reused?
- Which removed assets should leave the build?
- Did the studio return every required PCM WAV at the agreed sample rate and format?

BoothDiff answers those questions with one schema-versioned `manifest.json`, formula-safe human CSV views, actor sheets, and a technical delivery report.

## Install

Download the wheel from the [latest GitHub Release](https://github.com/KanadeK/boothdiff/releases/latest), then install it with Python 3.11 or newer:

```console
python -m pip install boothdiff-0.1.0-py3-none-any.whl
boothdiff --version
```

There are no runtime dependencies and no network calls.

## Quick start

Compile the reviewed example revision:

```console
boothdiff compile examples/old.csv examples/new.csv --out pickup-pack
```

The command writes:

```text
pickup-pack/
  manifest.json
  summary.md
  recording.csv
  reuse.csv
  retire.csv
  notes.csv
  actors/
```

Record or receive files named with each `asset_stem` from `recording.csv`, then verify them:

```console
boothdiff verify pickup-pack/manifest.json recordings --json verification.json
```

Valid names are `<asset_stem>.wav` and `<asset_stem>__take-<positive integer>.wav`. Matching is case-insensitive and recursive. Multiple valid takes are accepted and reported.

The downloadable example ZIP already contains old/new scripts, a compiled pack, and valid miniature WAV files, so this works immediately after extraction:

```console
boothdiff verify pack/manifest.json recordings
```

## Input contract

Both CSVs require `line_id`, `actor`, and `text`. They may also contain `scene`, `direction`, `pronunciation`, `locale`, and `supersedes`.

| Change | Result |
|---|---|
| New line or changed actor/text/direction/pronunciation/locale | `RECORD` |
| New ID explicitly points to an old-only ID with `supersedes`, audio fields unchanged | `REUSE` |
| Old line no longer exists and was not superseded | `RETIRE` |
| Only `scene` changed | `NOTE` |
| No meaningful change | Counted as unchanged; no work row |

`supersedes` is allowed only in the new script. BoothDiff deliberately does no fuzzy matching: an ambiguous guess must never become production authority.

See [Format reference](docs/format.md) for every field, filename rule, and manifest guarantee.

## Audio verification

`compile` defaults to mono, 48 kHz, 24-bit PCM. Change the policy when the production agreement differs:

```console
boothdiff compile old.csv new.csv --out pickup-pack \
  --sample-rate 44100 --bit-depth 16 --channels 2
```

`verify` checks every matching WAV for:

- readable, uncompressed PCM;
- exact sample rate, bit depth, and channel count;
- at least one audio frame;
- presence of at least one valid file per required line.

Extra WAV files are reported but do not fail verification. BoothDiff checks technical delivery, not acting quality, loudness, silence, clipping, or lip sync.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | Pack compiled or delivery passed |
| 1 | Completed negative result: pickups found with `--fail-on-pickups`, or delivery missing/invalid |
| 2 | Invalid input, invalid manifest, unsafe output location, or operational error |

Use `--fail-on-pickups` in CI when any new recording work should stop a content build:

```console
boothdiff compile old.csv new.csv --out pickup-pack --fail-on-pickups
```

The pack is still written before exit 1 so reviewers can inspect the required work.

## Privacy and safety

- Dialogue and audio stay on the local machine.
- Input text is never executed or interpolated into a shell command.
- JSON preserves exact reviewed text; spreadsheet-facing CSV cells neutralize formula prefixes.
- Output compilation refuses a non-empty directory instead of overwriting evidence.
- Filesystem stems are bounded ASCII derivatives with a digest of the exact line ID.
- Verification reads WAV metadata and never modifies recordings.

Report vulnerabilities through [SECURITY.md](SECURITY.md). Recovery steps for common failures are in [docs/recovery.md](docs/recovery.md).

## Development

```console
uv sync --locked --all-groups
uv run --no-sync python scripts/check.py
```

The release-equivalent gate formats/lints, type-checks, runs tests with at least 90% branch coverage, audits the exact hashed dependency set exported from `uv.lock`, builds every release asset, installs the wheel outside the source tree, and exercises both successful and failing delivery paths.

Contributions are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md) first. The design boundary and competitor review live in [SPEC.md](SPEC.md), [ADR-0001](docs/decisions/0001-local-deterministic-compiler.md), and [docs/research.md](docs/research.md).

## License

MITNC-1.0
