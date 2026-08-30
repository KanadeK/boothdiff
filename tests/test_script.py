from __future__ import annotations

import csv
from pathlib import Path

import pytest

from boothdiff.script import ScriptInputError, read_script

HEADERS = [
    "line_id",
    "actor",
    "text",
    "scene",
    "direction",
    "pronunciation",
    "locale",
    "supersedes",
]


def write_script(path: Path, rows: list[dict[str, str]], headers: list[str] = HEADERS) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows([{header: row.get(header, "") for header in headers} for row in rows])


def valid_row(**overrides: str) -> dict[str, str]:
    row = {
        "line_id": "hero-001",
        "actor": "Aster",
        "text": "  Keep   moving.  ",
        "scene": "intro",
        "direction": "urgent",
        "pronunciation": "",
        "locale": "en-US",
        "supersedes": "",
    }
    row.update(overrides)
    return row


def test_read_script_normalizes_outer_whitespace_and_preserves_internal_text(
    tmp_path: Path,
) -> None:
    source = tmp_path / "script.csv"
    write_script(source, [valid_row(line_id=" hero-001 ", actor=" Aster ")])

    script = read_script(source, role="new")

    assert len(script.lines) == 1
    assert script.lines[0].line_id == "hero-001"
    assert script.lines[0].actor == "Aster"
    assert script.lines[0].text == "Keep   moving."


@pytest.mark.parametrize("missing", ["line_id", "actor", "text"])
def test_read_script_rejects_missing_required_columns(tmp_path: Path, missing: str) -> None:
    source = tmp_path / "script.csv"
    headers = [header for header in HEADERS if header != missing]
    write_script(source, [valid_row()], headers)

    with pytest.raises(ScriptInputError, match=f"missing required column: {missing}"):
        read_script(source, role="new")


def test_read_script_rejects_unknown_columns(tmp_path: Path) -> None:
    source = tmp_path / "script.csv"
    write_script(source, [{**valid_row(), "emotion": "afraid"}], [*HEADERS, "emotion"])

    with pytest.raises(ScriptInputError, match="unknown column: emotion"):
        read_script(source, role="new")


@pytest.mark.parametrize("field", ["line_id", "actor", "text"])
def test_read_script_rejects_blank_required_values(tmp_path: Path, field: str) -> None:
    source = tmp_path / "script.csv"
    write_script(source, [valid_row(**{field: "  "})])

    with pytest.raises(ScriptInputError, match=f"row 2: {field} must not be blank"):
        read_script(source, role="new")


def test_read_script_rejects_duplicate_line_ids(tmp_path: Path) -> None:
    source = tmp_path / "script.csv"
    write_script(source, [valid_row(), valid_row(text="Again")])

    with pytest.raises(ScriptInputError, match="row 3: duplicate line_id hero-001"):
        read_script(source, role="new")


def test_old_script_rejects_supersedes_values(tmp_path: Path) -> None:
    source = tmp_path / "old.csv"
    write_script(source, [valid_row(supersedes="older-001")])

    with pytest.raises(ScriptInputError, match="row 2: supersedes is only valid in the new script"):
        read_script(source, role="old")
