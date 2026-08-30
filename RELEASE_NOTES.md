# BoothDiff v0.1.0

BoothDiff turns two approved dialogue CSV versions into a deterministic voice pickup pack, then checks whether delivered PCM WAV files are complete and technically consistent.

Highlights:

- explains every new-take reason instead of exposing a generic text diff;
- supports deliberate line-ID rekeys through `supersedes` without fuzzy guessing;
- emits actor sheets plus reuse, retirement, metadata-note, and authoritative JSON views;
- verifies recursive base/take WAV naming, 8/16/24/32-bit PCM policy, channels, sample rate, readability, and non-zero frames;
- stays offline with zero runtime dependencies;
- includes an executable example ZIP and SHA-256 checksums.

Install the attached wheel with Python 3.11 or newer. Extract the example ZIP and run `boothdiff verify pack/manifest.json recordings` for an immediate successful verification.
