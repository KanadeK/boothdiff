from __future__ import annotations

import re

import pytest

from boothdiff.compare import ChangeKind, ComparisonError, asset_stem, compare_scripts
from boothdiff.script import DialogueLine, Script


def line(line_id: str, **overrides: str) -> DialogueLine:
    values = {
        "actor": "Aster",
        "text": "Keep moving.",
        "scene": "one",
        "direction": "urgent",
        "pronunciation": "",
        "locale": "en-US",
        "supersedes": "",
    }
    values.update(overrides)
    return DialogueLine(line_id=line_id, **values)


def test_compare_classifies_record_reuse_retire_note_and_unchanged() -> None:
    old = Script(
        lines=(
            line("hero-001"),
            line("guard-old", actor="Guard", text="Halt!"),
            line("removed-001", actor="Guide", text="This way."),
            line("meta-001", text="Same words."),
            line("unchanged-001", text="No change."),
        )
    )
    new = Script(
        lines=(
            line("hero-001", text="Keep going.", direction="breathless"),
            line("guard-new", actor="Guard", text="Halt!", supersedes="guard-old"),
            line("new-001", actor="Nox", text="At last."),
            line("meta-001", text="Same words.", scene="two"),
            line("unchanged-001", text="No change."),
        )
    )

    comparison = compare_scripts(old, new)

    assert [(item.line_id, item.kind, item.reasons) for item in comparison.record] == [
        ("hero-001", ChangeKind.RECORD, ("TEXT_CHANGED", "DIRECTION_CHANGED")),
        ("new-001", ChangeKind.RECORD, ("NEW_LINE",)),
    ]
    assert [(item.line_id, item.old_line_id, item.reasons) for item in comparison.reuse] == [
        ("guard-new", "guard-old", ("LINE_ID_CHANGED",))
    ]
    assert [(item.line_id, item.kind) for item in comparison.retire] == [
        ("removed-001", ChangeKind.RETIRE)
    ]
    assert [(item.line_id, item.reasons) for item in comparison.notes] == [
        ("meta-001", ("SCENE_CHANGED",))
    ]
    assert comparison.unchanged_count == 1


def test_rekey_with_audio_changes_requires_recording_and_keeps_old_id() -> None:
    old = Script(lines=(line("old-id", text="Wait."),))
    new = Script(lines=(line("new-id", text="Wait!", supersedes="old-id"),))

    change = compare_scripts(old, new).record[0]

    assert change.old_line_id == "old-id"
    assert change.reasons == ("LINE_ID_CHANGED", "TEXT_CHANGED")


@pytest.mark.parametrize(
    ("new_lines", "message"),
    [
        ((line("new", supersedes="missing"),), "supersedes unknown old line_id missing"),
        (
            (line("new-a", supersedes="old"), line("new-b", supersedes="old")),
            "old line_id old is superseded more than once",
        ),
        ((line("old", supersedes="old"),), "existing line_id old cannot declare supersedes"),
    ],
)
def test_compare_rejects_invalid_supersedes(
    new_lines: tuple[DialogueLine, ...], message: str
) -> None:
    old = Script(lines=(line("old"),))

    with pytest.raises(ComparisonError, match=message):
        compare_scripts(old, Script(lines=new_lines))


def test_asset_stem_is_bounded_ascii_safe_deterministic_and_distinct() -> None:
    first = asset_stem("角色/第一句")
    second = asset_stem("角色/第二句")

    assert first == asset_stem("角色/第一句")
    assert first != second
    assert len(first) <= 64
    assert re.fullmatch(r"[a-z0-9-]+", first)
