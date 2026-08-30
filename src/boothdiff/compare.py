"""Pure dialogue-version comparison."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from boothdiff.script import DialogueLine, Script

AUDIO_FIELDS = ("actor", "text", "direction", "pronunciation", "locale")
REASON_BY_FIELD = {
    "actor": "ACTOR_CHANGED",
    "text": "TEXT_CHANGED",
    "direction": "DIRECTION_CHANGED",
    "pronunciation": "PRONUNCIATION_CHANGED",
    "locale": "LOCALE_CHANGED",
}


class ComparisonError(ValueError):
    """The two individually valid scripts do not form a valid version pair."""


class ChangeKind(StrEnum):
    RECORD = "RECORD"
    REUSE = "REUSE"
    RETIRE = "RETIRE"
    NOTE = "NOTE"


@dataclass(frozen=True, slots=True)
class Change:
    kind: ChangeKind
    line: DialogueLine
    reasons: tuple[str, ...]
    old_line: DialogueLine | None = None

    @property
    def line_id(self) -> str:
        return self.line.line_id

    @property
    def old_line_id(self) -> str | None:
        return self.old_line.line_id if self.old_line else None

    @property
    def asset_stem(self) -> str:
        return asset_stem(self.line.line_id)

    @property
    def old_asset_stem(self) -> str | None:
        return asset_stem(self.old_line.line_id) if self.old_line else None


@dataclass(frozen=True, slots=True)
class Comparison:
    record: tuple[Change, ...]
    reuse: tuple[Change, ...]
    retire: tuple[Change, ...]
    notes: tuple[Change, ...]
    unchanged_count: int


def asset_stem(value: str) -> str:
    """Return a bounded ASCII filename stem tied to the exact source value."""

    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    prefix = re.sub(r"[^a-z0-9]+", "-", ascii_value.casefold()).strip("-") or "line"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]
    return f"{prefix[:47].rstrip('-')}-{digest}"


def compare_scripts(old: Script, new: Script) -> Comparison:
    """Classify every meaningful difference between validated script versions."""

    old_by_id = {line.line_id: line for line in old.lines}
    new_by_id = {line.line_id: line for line in new.lines}
    superseded: set[str] = set()
    buckets: dict[ChangeKind, list[Change]] = {kind: [] for kind in ChangeKind}
    unchanged_count = 0

    for current in sorted(new.lines, key=_line_sort_key):
        previous: DialogueLine | None
        rekeyed = False
        if current.supersedes:
            if current.line_id in old_by_id:
                raise ComparisonError(
                    f"existing line_id {current.line_id} cannot declare supersedes"
                )
            previous = old_by_id.get(current.supersedes)
            if previous is None:
                raise ComparisonError(f"supersedes unknown old line_id {current.supersedes}")
            if current.supersedes in new_by_id:
                raise ComparisonError(
                    f"superseded old line_id {current.supersedes} still exists in new script"
                )
            if current.supersedes in superseded:
                raise ComparisonError(
                    f"old line_id {current.supersedes} is superseded more than once"
                )
            superseded.add(current.supersedes)
            rekeyed = True
        else:
            previous = old_by_id.get(current.line_id)

        if previous is None:
            buckets[ChangeKind.RECORD].append(Change(ChangeKind.RECORD, current, ("NEW_LINE",)))
            continue

        reasons = _change_reasons(previous, current, rekeyed=rekeyed)
        audio_changed = any(reason in REASON_BY_FIELD.values() for reason in reasons)
        if audio_changed:
            buckets[ChangeKind.RECORD].append(Change(ChangeKind.RECORD, current, reasons, previous))
        elif rekeyed:
            buckets[ChangeKind.REUSE].append(Change(ChangeKind.REUSE, current, reasons, previous))
        elif reasons:
            buckets[ChangeKind.NOTE].append(Change(ChangeKind.NOTE, current, reasons, previous))
        else:
            unchanged_count += 1

    for previous in sorted(old.lines, key=_line_sort_key):
        if previous.line_id not in new_by_id and previous.line_id not in superseded:
            buckets[ChangeKind.RETIRE].append(
                Change(ChangeKind.RETIRE, previous, ("REMOVED_LINE",), previous)
            )

    return Comparison(
        record=tuple(buckets[ChangeKind.RECORD]),
        reuse=tuple(buckets[ChangeKind.REUSE]),
        retire=tuple(buckets[ChangeKind.RETIRE]),
        notes=tuple(buckets[ChangeKind.NOTE]),
        unchanged_count=unchanged_count,
    )


def _change_reasons(
    previous: DialogueLine, current: DialogueLine, *, rekeyed: bool
) -> tuple[str, ...]:
    reasons: list[str] = []
    if rekeyed:
        reasons.append("LINE_ID_CHANGED")
    reasons.extend(
        REASON_BY_FIELD[field]
        for field in AUDIO_FIELDS
        if getattr(previous, field) != getattr(current, field)
    )
    if previous.scene != current.scene:
        reasons.append("SCENE_CHANGED")
    return tuple(reasons)


def _line_sort_key(line: DialogueLine) -> tuple[str, str]:
    return (line.line_id.casefold(), line.line_id)
