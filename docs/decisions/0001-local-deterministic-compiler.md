# ADR-0001: Use a local deterministic compiler with explicit rekeys

## Status

Accepted

## Date

2026-08-30

## Context

Dialogue production needs a reproducible answer to three questions: what must be recorded again, what existing audio can be reused under a new ID, and whether the returned audio satisfies the agreed technical contract. The inputs may contain unreleased story text, so cloud processing is not a neutral dependency. Fuzzy rename detection would also turn a probabilistic guess into production authority.

## Decision

Use a standard-library Python compiler. Treat old/new CSV files as reviewed inputs, require `supersedes` for ID changes, emit one schema-versioned JSON authority plus derived views, and verify local PCM WAV files without modifying them.

## Alternatives considered

### Recording application

Rejected because mature open-source recorders already exist and recording does not solve version reconciliation.

### AI or fuzzy rename inference

Rejected because ambiguous dialogue and repeated barks make silent false matches costly. Explicit rekeys are reviewable and deterministic.

### Hosted web service

Rejected because it adds authentication, storage, and confidentiality risk without helping the compiler's core algorithm.

### External audio tooling

Rejected for v0.1.0. Python's `wave` module validates the required uncompressed PCM contract and keeps installation small. Compressed or containerized audio can be added later only with an explicit format decision.

## Consequences

- Users get identical packs for identical inputs and can inspect every reason.
- Unicode dialogue is preserved, while filesystem-facing names are bounded ASCII derivatives.
- Rekeys require deliberate metadata rather than a best-effort guess.
- v0.1.0 does not validate FLAC, MP3, BWF metadata, loudness, silence, or artistic performance.
