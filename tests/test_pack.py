from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from boothdiff.compare import Comparison, compare_scripts
from boothdiff.pack import AudioPolicy, PackWriteError, write_pack
from boothdiff.script import DialogueLine, Script


def line(line_id: str, **overrides: str) -> DialogueLine:
    values = {
        "actor": "A/B",
        "text": "Ready.",
        "scene": "one",
        "direction": "",
        "pronunciation": "",
        "locale": "en-US",
        "supersedes": "",
    }
    values.update(overrides)
    return DialogueLine(line_id=line_id, **values)


def comparison_fixture() -> Comparison:
    old = Script(
        lines=(
            line("changed", text="Old."),
            line("old-id", actor="Guide", text="Follow me."),
            line("removed", text="Gone."),
            line("meta", scene="one", text="Same."),
        )
    )
    new = Script(
        lines=(
            line("changed", text="=SUM(A1:A2)"),
            line("new-id", actor="Guide", text="Follow me.", supersedes="old-id"),
            line("meta", scene="two", text="Same."),
        )
    )
    return compare_scripts(old, new)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def test_write_pack_emits_authoritative_manifest_and_all_views(tmp_path: Path) -> None:
    output = tmp_path / "pack"

    write_pack(
        comparison_fixture(),
        AudioPolicy(sample_rate=48_000, bit_depth=24, channels=1),
        output,
    )

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["audio_policy"] == {"bit_depth": 24, "channels": 1, "sample_rate": 48_000}
    assert manifest["summary"] == {
        "notes": 1,
        "record": 1,
        "retire": 1,
        "reuse": 1,
        "unchanged": 0,
    }
    assert manifest["record"][0]["text"] == "=SUM(A1:A2)"
    assert manifest["reuse"][0]["old_line_id"] == "old-id"
    assert manifest["retire"][0]["line_id"] == "removed"

    recording_rows = read_csv(output / "recording.csv")
    assert recording_rows[0]["text"] == "'=SUM(A1:A2)"
    assert read_csv(output / "reuse.csv")[0]["old_line_id"] == "old-id"
    assert read_csv(output / "retire.csv")[0]["line_id"] == "removed"
    assert read_csv(output / "notes.csv")[0]["line_id"] == "meta"
    actor_sheets = list((output / "actors").glob("*.csv"))
    assert len(actor_sheets) == 1
    assert read_csv(actor_sheets[0])[0]["line_id"] == "changed"
    assert "1 pickup" in (output / "summary.md").read_text(encoding="utf-8")


def test_write_pack_is_byte_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    comparison = comparison_fixture()
    policy = AudioPolicy(sample_rate=44_100, bit_depth=16, channels=2)

    write_pack(comparison, policy, first)
    write_pack(comparison, policy, second)

    assert snapshot(first) == snapshot(second)


def test_write_pack_refuses_non_empty_output_without_touching_it(tmp_path: Path) -> None:
    output = tmp_path / "pack"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")

    with pytest.raises(PackWriteError, match="output directory is not empty"):
        write_pack(comparison_fixture(), AudioPolicy(48_000, 24, 1), output)

    assert sentinel.read_text(encoding="utf-8") == "keep"
