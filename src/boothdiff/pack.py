"""Deterministic delivery-pack writer."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from boothdiff import __version__
from boothdiff.compare import Change, Comparison, asset_stem

CSV_FIELDS = (
    "kind",
    "line_id",
    "asset_stem",
    "actor",
    "text",
    "scene",
    "direction",
    "pronunciation",
    "locale",
    "reasons",
    "old_line_id",
    "old_asset_stem",
)
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class PackWriteError(ValueError):
    """The requested output location cannot safely receive a pack."""


@dataclass(frozen=True, slots=True)
class AudioPolicy:
    sample_rate: int
    bit_depth: int
    channels: int


def write_pack(comparison: Comparison, policy: AudioPolicy, output: Path) -> None:
    """Write a complete pack without replacing any existing content."""

    if output.exists():
        if not output.is_dir():
            raise PackWriteError(f"output path is not a directory: {output}")
        if any(output.iterdir()):
            raise PackWriteError(f"output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)

    manifest = {
        "schema_version": 1,
        "tool": {"name": "boothdiff", "version": __version__},
        "audio_policy": {
            "sample_rate": policy.sample_rate,
            "bit_depth": policy.bit_depth,
            "channels": policy.channels,
        },
        "summary": _summary(comparison),
        "record": [_manifest_entry(change) for change in comparison.record],
        "reuse": [_manifest_entry(change) for change in comparison.reuse],
        "retire": [_manifest_entry(change) for change in comparison.retire],
        "notes": [_manifest_entry(change) for change in comparison.notes],
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    _write_csv(output / "recording.csv", comparison.record)
    _write_csv(output / "reuse.csv", comparison.reuse)
    _write_csv(output / "retire.csv", comparison.retire)
    _write_csv(output / "notes.csv", comparison.notes)
    _write_actor_sheets(output / "actors", comparison.record)
    (output / "summary.md").write_text(
        _summary_markdown(comparison), encoding="utf-8", newline="\n"
    )


def _summary(comparison: Comparison) -> dict[str, int]:
    return {
        "record": len(comparison.record),
        "reuse": len(comparison.reuse),
        "retire": len(comparison.retire),
        "notes": len(comparison.notes),
        "unchanged": comparison.unchanged_count,
    }


def _manifest_entry(change: Change) -> dict[str, Any]:
    line = change.line
    return {
        "kind": change.kind.value,
        "line_id": line.line_id,
        "asset_stem": change.asset_stem,
        "actor": line.actor,
        "text": line.text,
        "scene": line.scene,
        "direction": line.direction,
        "pronunciation": line.pronunciation,
        "locale": line.locale,
        "reasons": list(change.reasons),
        "old_line_id": change.old_line_id,
        "old_asset_stem": change.old_asset_stem,
    }


def _csv_entry(change: Change) -> dict[str, str]:
    entry = _manifest_entry(change)
    return {
        field: _spreadsheet_cell(", ".join(entry[field]) if field == "reasons" else entry[field])
        for field in CSV_FIELDS
    }


def _spreadsheet_cell(value: object) -> str:
    text = "" if value is None else str(value)
    return f"'{text}" if text.startswith(FORMULA_PREFIXES) else text


def _write_csv(path: Path, changes: tuple[Change, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(_csv_entry(change) for change in changes)


def _write_actor_sheets(directory: Path, changes: tuple[Change, ...]) -> None:
    directory.mkdir()
    actors = sorted({change.line.actor for change in changes}, key=lambda value: value.casefold())
    for actor in actors:
        actor_changes = tuple(change for change in changes if change.line.actor == actor)
        _write_csv(directory / f"actor-{asset_stem(actor)}.csv", actor_changes)


def _summary_markdown(comparison: Comparison) -> str:
    counts = _summary(comparison)
    actor_count = len({change.line.actor for change in comparison.record})
    return (
        "# BoothDiff delivery summary\n\n"
        f"- {counts['record']} pickup(s) to record\n"
        f"- {counts['reuse']} asset(s) to reuse\n"
        f"- {counts['retire']} asset(s) to retire\n"
        f"- {counts['notes']} metadata note(s)\n"
        f"- {counts['unchanged']} unchanged line(s)\n"
        f"- {actor_count} actor sheet(s)\n\n"
        "`manifest.json` is the authoritative machine-readable result.\n"
    )
