# Format reference

## Dialogue CSV

Files are UTF-8 CSV. A UTF-8 BOM is accepted. Column names are exact and duplicate or unknown columns are rejected.

| Column | Required | Meaning | Affects audio |
|---|---:|---|---:|
| `line_id` | yes | Stable, unique production identifier | filename authority |
| `actor` | yes | Performer or voice role | yes |
| `text` | yes | Approved spoken text | yes |
| `scene` | no | Human grouping metadata | no |
| `direction` | no | Performance direction | yes |
| `pronunciation` | no | Approved pronunciation guidance | yes |
| `locale` | no | Language/locale identifier | yes |
| `supersedes` | new only | Exact old-only `line_id` replaced by this row | explicit rekey |

Outer whitespace in values is removed; internal text is preserved. Required values cannot be blank. A file may contain at most 100,000 rows and 25 MiB.

## Comparison rules

Rows are matched by `line_id`, except for an explicit `supersedes` rekey. A superseded ID must exist in the old script, must not remain in the new script, and may be claimed only once.

Reasons have stable order: `LINE_ID_CHANGED`, then changes to actor, text, direction, pronunciation, locale, and finally scene. A rekey with any audio-field change is `RECORD`, not `REUSE`.

## Pack files

`manifest.json` is authoritative. It contains schema version 1, tool version, the exact audio policy, counts, and ordered arrays named `record`, `reuse`, `retire`, and `notes`.

CSV and Markdown files are derived views. CSV cells beginning with `=`, `+`, `-`, `@`, tab, or carriage return receive a leading apostrophe so opening a sheet cannot evaluate reviewed dialogue as a formula. The exact original remains in JSON.

The `asset_stem` is a lowercase ASCII prefix plus the first 12 hexadecimal characters of a SHA-256 digest over the exact UTF-8 line ID. It is deterministic, collision-resistant for this workflow, and at most 60 characters in the current implementation.

## WAV delivery

Verification searches recursively for `.wav` files. A required stem matches either:

```text
<asset_stem>.wav
<asset_stem>__take-<positive integer>.wav
```

Names are matched case-insensitively. `take-0`, negative takes, missing numbers, and extra suffixes do not match and are reported as extras.

Only uncompressed PCM readable by Python's `wave` module is valid. Sample rate, sample width, and channel count must exactly equal `audio_policy`, and frame count must be positive. If any matching take is invalid, the line is invalid even when another take is valid; this prevents a broken delivered file from being silently ignored.

The optional verification JSON report is deterministic and contains `passed`, `required`, `satisfied`, per-line results, and extra WAV paths. Paths are relative to the recordings directory and use `/` separators.
