# Implementation Plan: BoothDiff v0.1.0

## Architecture decisions

- Use a dependency-free Python runtime so script text and audio never need a service.
- Separate boundary parsing, pure classification, artifact rendering, and WAV verification.
- Make `manifest.json` the sole authority; derived CSV/Markdown are replaceable views.
- Require explicit `supersedes` instead of probabilistic rename guesses.

## Phase 1: contract and compiler

1. Initialize packaging and test tooling.
2. Implement strict CSV parsing and immutable contracts test-first.
3. Implement deterministic classification and asset naming test-first.
4. Compile the manifest and actor work sheets with formula-safe views.

Checkpoint: focused tests pass and the example pack is deterministic.

## Phase 2: delivery verification

5. Implement PCM WAV inspection and filename matching test-first.
6. Implement `verify` reporting and exit semantics.
7. Exercise a real example pack with generated PCM fixtures.

Checkpoint: valid delivery passes; missing, corrupt, and wrong-policy deliveries fail.

## Phase 3: release surface

8. Add README, format reference, recovery guide, changelog, security and contribution files.
9. Add one-command release gate, cross-platform CI, and tag release workflow.
10. Build and inspect wheel, sdist, example archive, and checksums; fresh-install smoke test.

Checkpoint: clean local release-equivalent gate passes at >=90% branch coverage.

## Phase 4: public closure

11. Conduct correctness/readability/architecture/security/performance review and repair findings.
12. Create and push public repository; wait for CI.
13. Tag and publish v0.1.0; verify assets, anonymous download/install, and contributor hygiene.
14. Send Gmail completion notice with verified links and commands.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Similarity to recording or AI-voice tools | Product appears redundant | Keep the boundary on version reconciliation and delivery evidence; document inspected competitors |
| CSV/filename injection | Unsafe operator artifacts | Never execute input; formula-neutralize CSV; derive bounded ASCII asset stems |
| Windows path and WAV differences | CI-only failures | Cross-platform matrix and stdlib-only PCM reader |
| GitHub CLI authentication is stale | Remote closure delayed | Finish a clean local release, then use fresh official auth or the installed GitHub connector without weakening verification |

## Open questions

None that change v0.1.0 scope.
