# Failure recovery

BoothDiff fails fast and leaves the source scripts and recordings untouched.

## Compile exits 2

Read the single stderr diagnostic and correct the named boundary:

- missing/unknown/duplicate CSV column: repair the header;
- blank or duplicate `line_id`: repair the reviewed source data;
- invalid `supersedes`: point to one old-only ID or remove it;
- non-empty output directory: choose a new directory or archive the existing evidence first.

Do not merge old output into a newly compiled pack. The manifest and its views are one deterministic unit.

## Compile exits 1

This happens only with `--fail-on-pickups` and means the pack compiled successfully but contains recording work. Open `summary.md`, distribute `actors/*.csv`, and retain `manifest.json` for delivery verification.

## Verify exits 1

Open the console result or the file requested with `--json`:

- `missing`: no correctly named WAV matched the required stem;
- `invalid`: at least one matching WAV is unreadable, empty, or violates the audio policy;
- `extras`: informational files that matched no required stem.

Correct or replace the delivered files, then run the same verify command again. Do not edit `manifest.json` to make a delivery pass; recompile from approved scripts if the production policy or required lines changed.

## Verify exits 2

The manifest is unreadable or violates schema version 1, the recordings directory is absent, or the JSON report cannot be written. Restore the original pack or recompile it from the same approved inputs.

## Preserve evidence

For a disputed handoff, keep the old/new CSVs, the complete compiled pack, the recordings directory, and the JSON verification report together. `SHA256SUMS` in a GitHub Release covers the distributed wheel, source archive, and executable example ZIP; it does not checksum a user's production dialogue or recordings.
