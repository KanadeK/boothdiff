"""Strict dialogue CSV boundary."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

MAX_INPUT_BYTES = 25 * 1024 * 1024
MAX_ROWS = 100_000
REQUIRED_COLUMNS = ("line_id", "actor", "text")
OPTIONAL_COLUMNS = ("scene", "direction", "pronunciation", "locale", "supersedes")
ALLOWED_COLUMNS = frozenset((*REQUIRED_COLUMNS, *OPTIONAL_COLUMNS))


class ScriptInputError(ValueError):
    """The dialogue CSV does not satisfy the public input contract."""


@dataclass(frozen=True, slots=True)
class DialogueLine:
    line_id: str
    actor: str
    text: str
    scene: str = ""
    direction: str = ""
    pronunciation: str = ""
    locale: str = ""
    supersedes: str = ""


@dataclass(frozen=True, slots=True)
class Script:
    lines: tuple[DialogueLine, ...]


def read_script(path: Path, *, role: Literal["old", "new"]) -> Script:
    """Read and validate one old or new dialogue CSV."""

    try:
        if path.stat().st_size > MAX_INPUT_BYTES:
            raise ScriptInputError(f"input exceeds {MAX_INPUT_BYTES} bytes: {path}")
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return _read_rows(csv.DictReader(handle), path=path, role=role)
    except ScriptInputError:
        raise
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ScriptInputError(f"cannot read script {path}: {exc}") from exc


def _read_rows(reader: csv.DictReader[str], *, path: Path, role: Literal["old", "new"]) -> Script:
    headers = reader.fieldnames
    if headers is None:
        raise ScriptInputError(f"script has no header: {path}")
    if len(headers) != len(set(headers)):
        raise ScriptInputError("duplicate column name")

    missing = [column for column in REQUIRED_COLUMNS if column not in headers]
    if missing:
        raise ScriptInputError(f"missing required column: {missing[0]}")
    unknown = sorted(set(headers) - ALLOWED_COLUMNS)
    if unknown:
        raise ScriptInputError(f"unknown column: {unknown[0]}")

    seen: set[str] = set()
    lines: list[DialogueLine] = []
    for row_number, raw in enumerate(reader, start=2):
        if len(lines) >= MAX_ROWS:
            raise ScriptInputError(f"script exceeds {MAX_ROWS} rows")
        if None in raw:
            raise ScriptInputError(f"row {row_number}: too many values")
        values = {column: (raw.get(column) or "").strip() for column in ALLOWED_COLUMNS}
        for column in REQUIRED_COLUMNS:
            if not values[column]:
                raise ScriptInputError(f"row {row_number}: {column} must not be blank")
        line_id = values["line_id"]
        if line_id in seen:
            raise ScriptInputError(f"row {row_number}: duplicate line_id {line_id}")
        if role == "old" and values["supersedes"]:
            raise ScriptInputError(f"row {row_number}: supersedes is only valid in the new script")
        seen.add(line_id)
        lines.append(DialogueLine(**values))
    return Script(lines=tuple(lines))
