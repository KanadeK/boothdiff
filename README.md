# BoothDiff

Turn two approved dialogue scripts into actor-ready pickup sheets, then prove the returned WAV delivery is complete and technically consistent.

BoothDiff is offline, deterministic, and dependency-free at runtime. It does not record, synthesize, translate, upload, or guess rewritten line IDs.

> Status: v0.1.0 is under active construction. The executable quick start and release assets will be added after the implementation gate passes.

## Contract

See [SPEC.md](SPEC.md) for the frozen v0.1.0 behavior and [docs/research.md](docs/research.md) for the competitor boundary.

## Development

```powershell
uv sync --locked --all-groups
uv run --no-sync pytest
uv run --no-sync python scripts/check.py
```

## License

MIT
