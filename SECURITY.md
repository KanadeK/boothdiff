# Security policy

## Supported versions

The latest GitHub Release is supported. Before the first stable release, fixes are made on `main` and included in the next patch release.

## Report a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/KanadeK/boothdiff/security/advisories/new). Do not publish unreleased dialogue, recordings, credentials, or an exploitable report in a public issue.

Include the BoothDiff version, operating system, minimal reproduction, impact, and whether crafted CSV, JSON, filenames, or WAV content is required. You should receive an acknowledgement within seven days. No bounty is promised.

## Security boundary

BoothDiff processes local untrusted files without executing their content. Its relevant boundaries are CSV parsing, manifest parsing, filesystem enumeration, CSV export, and PCM WAV metadata reading.

The project deliberately:

- has no runtime dependencies, network client, telemetry, plugin loader, or shell invocation;
- caps input CSV size and row count;
- validates manifest schema and bounded ASCII asset stems;
- neutralizes spreadsheet formula prefixes only in CSV views while preserving JSON authority;
- refuses to overwrite non-empty pack directories;
- pins GitHub Actions by full commit SHA and audits hashed versions exported from `uv.lock`.

BoothDiff does not sandbox the Python interpreter or promise safe processing on a compromised filesystem. Run it with the minimum file permissions needed for the scripts, output directory, and recordings tree.
