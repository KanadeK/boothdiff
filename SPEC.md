# Spec: BoothDiff v0.1.0

## Objective

BoothDiff is a local-first command-line compiler for voice-production pickups. Given an approved old and new dialogue CSV, it produces deterministic actor-specific recording sheets plus a machine-readable manifest, then verifies that delivered PCM WAV files cover every required line and match the declared audio policy.

The user is an indie game, animation, dubbing, or narration team that currently reconciles line IDs and script revisions by spreadsheet. Success means the tool turns real versioned inputs into actionable artifacts and catches missing, malformed, or mis-specified deliveries without cloud AI or media uploads.

## Product boundary

BoothDiff does:

- classify added, removed, rekeyed, changed, and metadata-only dialogue rows;
- explain every recording-affecting reason;
- compile authoritative JSON plus formula-safe CSV and Markdown views;
- verify required WAV presence, readability, channel count, sample rate, sample width, and non-zero frames.

BoothDiff does not:

- record or edit audio;
- synthesize speech, translate, rewrite, or judge performance;
- guess renamed line IDs. A new row must explicitly declare `supersedes`;
- mutate an audio library or overwrite a non-empty output directory.

## Input contract

Both CSV files require `line_id`, `actor`, and `text`. Optional columns are `scene`, `direction`, `pronunciation`, `locale`, and `supersedes`.

- `line_id` is unique and non-empty in each file.
- Required text fields are trimmed only at their outer edges; internal whitespace and punctuation remain significant.
- `supersedes` must be empty in the old file. In the new file it may reference exactly one old-only ID, and each old ID may be superseded once.
- Audio-affecting fields are `actor`, `text`, `direction`, `pronunciation`, and `locale`.
- `scene` is administrative metadata. A scene-only change is reported but does not require a pickup.
- Inputs larger than 25 MiB or 100,000 rows fail before compilation.

## Classification contract

- `RECORD`: a new line or any audio-affecting field changed.
- `REUSE`: a line was explicitly rekeyed with identical audio-affecting fields; the report maps the old asset stem to the new stem.
- `RETIRE`: an old line is absent and was not superseded.
- `NOTE`: only administrative metadata changed.
- Unchanged rows are counted but omitted from work sheets.

One record may contain multiple ordered reasons. JSON preserves the exact source strings. CSV protects cells beginning with spreadsheet-formula prefixes by adding a leading apostrophe.

## CLI contract

```text
boothdiff compile OLD.csv NEW.csv --out PACK_DIR
  [--sample-rate 48000] [--bit-depth 24] [--channels 1]
  [--fail-on-pickups]

boothdiff verify PACK_DIR/manifest.json RECORDINGS_DIR
  [--json REPORT.json]

boothdiff --version
```

- `compile` returns 0 on a valid pack, 1 only when `--fail-on-pickups` is set and recording work exists, and 2 for invalid input or operational failure.
- `verify` returns 0 when every required line has at least one valid WAV, 1 for a complete verification with missing/invalid deliveries, and 2 for invalid manifests or operational failure.
- Public stdout is concise and deterministic. Diagnostics go to stderr.

## Pack contract

`compile` writes only to a missing or empty directory:

```text
manifest.json             authoritative schema-versioned result
summary.md                human overview and commands
recording.csv             all required pickups
reuse.csv                 explicit asset rekeys that can reuse audio
retire.csv                assets no longer referenced
notes.csv                 metadata-only changes
actors/<actor-slug>.csv   actor-specific pickup sheet
```

Every record contains a deterministic ASCII-safe `asset_stem` derived from the exact line ID. Actor filename collisions are resolved by a digest suffix, never by filesystem order.

## WAV verification

- Search recursively under the supplied recordings directory.
- A required asset matches `<asset_stem>.wav` or `<asset_stem>__take-<positive integer>.wav`, case-insensitively.
- Only uncompressed PCM readable by Python's `wave` module is accepted.
- Sample rate, bit depth, and channels must equal the policy stored in the manifest; frame count must be positive.
- Multiple valid takes satisfy one line and are all reported. Extra WAV files are reported but do not fail verification.

## Tech stack

- Python 3.11+ with `argparse`, `csv`, `dataclasses`, `hashlib`, `json`, `pathlib`, and `wave`.
- No runtime dependencies, network calls, telemetry, database, or browser UI.
- Hatchling build backend; uv lockfile for development tools.
- Pytest, coverage, Ruff, mypy, and pip-audit are release gates.

## Project structure

```text
src/boothdiff/        package, contracts, compiler, writers, WAV verifier, CLI
tests/                unit, integration, and CLI tests
examples/             reviewed old/new scripts and generated expected summary
docs/                 research, decisions, format reference, failure recovery
scripts/check.py      one-command release-equivalent local gate
.github/workflows/    cross-platform CI and tag release automation
tasks/                implementation plan and completion ledger
```

## Code style

```python
def compile_changes(old: Script, new: Script, policy: AudioPolicy) -> PickupPack:
    """Return a deterministic pack from already validated boundary objects."""
```

Use immutable dataclasses for contracts, pure functions for classification, explicit exceptions at boundaries, and no broad exception swallowing.

## Testing strategy

- Unit tests cover row validation, classification, reason ordering, rekeys, asset stems, CSV neutralization, and WAV inspection.
- Integration tests compile real fixtures and verify valid/missing/wrong-format deliveries.
- CLI tests assert stdout, stderr, artifacts, and exit codes.
- Branch coverage must be at least 90%; no skipped tests.
- Release checks build wheel/sdist, inspect archives, install the wheel into an isolated environment, run the demo, and verify failure paths.

## Boundaries

- Always: preserve exact text in JSON, validate external files once, write deterministically, test failures, stage exact paths, verify contributors before release.
- Ask first: none inside this explicitly authorized v0.1.0 scope. New cloud, recording, translation, or audio-mutation features require a later decision.
- Never: execute input, infer renamed IDs, overwrite non-empty directories, weaken tests to pass, include secrets, or describe local success as a public release.

## Success criteria

1. Representative competitor research documents a non-overlapping product boundary.
2. The example old/new scripts produce RECORD, REUSE, RETIRE, and NOTE cases with stable artifacts.
3. A valid example WAV set passes verification; missing, corrupt, wrong-rate, duplicate-ID, bad-supersedes, and non-empty-output cases fail with documented exit codes.
4. The full local gate passes on a clean checkout with at least 90% branch coverage.
5. Windows and Ubuntu CI pass from the committed uv lockfile.
6. GitHub has a public `KanadeK/boothdiff` repository, annotated `v0.1.0` tag, non-draft release, wheel/sdist/example pack/checksum assets, and one expected contributor.
7. A freshly downloaded wheel installs and runs outside the source tree.
8. Gmail completion notice is sent only after criteria 1-7 are verified.

## Open questions resolved for v0.1.0

- Stable-ID renames are explicit via `supersedes`; fuzzy matching is deliberately excluded.
- WAV verification checks technical delivery, not artistic quality.
- GitHub Release is the distribution channel; PyPI publication is outside this release.
