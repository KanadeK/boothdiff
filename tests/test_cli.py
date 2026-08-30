from __future__ import annotations

import json
import wave
from pathlib import Path

import pytest

from boothdiff.cli import entrypoint


def test_version_prints_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        entrypoint(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out == "boothdiff 0.1.0\n"


def write_scripts(tmp_path: Path) -> tuple[Path, Path]:
    old = tmp_path / "old.csv"
    new = tmp_path / "new.csv"
    old.write_text("line_id,actor,text\nhero-1,Hero,Wait.\n", encoding="utf-8")
    new.write_text("line_id,actor,text\nhero-1,Hero,Move.\n", encoding="utf-8")
    return old, new


def write_valid_wav(path: Path) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(3)
        handle.setframerate(48_000)
        handle.writeframes(b"\x00" * 24)


def test_compile_command_writes_pack_and_reports_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_scripts(tmp_path)
    output = tmp_path / "pack"

    exit_code = entrypoint(["compile", str(old), str(new), "--out", str(output)])

    assert exit_code == 0
    assert (
        json.loads((output / "manifest.json").read_text(encoding="utf-8"))["summary"]["record"] == 1
    )
    captured = capsys.readouterr()
    assert captured.out == f"Compiled 1 pickup(s) to {output}\n"
    assert captured.err == ""


def test_compile_fail_on_pickups_returns_one_after_writing_pack(tmp_path: Path) -> None:
    old, new = write_scripts(tmp_path)
    output = tmp_path / "pack"

    exit_code = entrypoint(
        ["compile", str(old), str(new), "--out", str(output), "--fail-on-pickups"]
    )

    assert exit_code == 1
    assert (output / "manifest.json").is_file()


def test_compile_invalid_input_returns_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = tmp_path / "old.csv"
    new = tmp_path / "new.csv"
    old.write_text("line_id,text\nhero-1,Wait.\n", encoding="utf-8")
    new.write_text("line_id,actor,text\nhero-1,Hero,Move.\n", encoding="utf-8")

    exit_code = entrypoint(["compile", str(old), str(new), "--out", str(tmp_path / "pack")])

    assert exit_code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error: missing required column: actor" in captured.err


def test_verify_command_passes_and_writes_json_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_scripts(tmp_path)
    pack = tmp_path / "pack"
    assert entrypoint(["compile", str(old), str(new), "--out", str(pack)]) == 0
    capsys.readouterr()
    manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    write_valid_wav(recordings / f"{manifest['record'][0]['asset_stem']}.wav")
    report_path = tmp_path / "report.json"

    exit_code = entrypoint(
        ["verify", str(pack / "manifest.json"), str(recordings), "--json", str(report_path)]
    )

    assert exit_code == 0
    assert json.loads(report_path.read_text(encoding="utf-8"))["passed"] is True
    captured = capsys.readouterr()
    assert captured.out == "Verification passed: 1/1 required line(s) satisfied; 0 extra WAV(s).\n"
    assert captured.err == ""


def test_verify_negative_result_returns_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old, new = write_scripts(tmp_path)
    pack = tmp_path / "pack"
    assert entrypoint(["compile", str(old), str(new), "--out", str(pack)]) == 0
    capsys.readouterr()
    recordings = tmp_path / "recordings"
    recordings.mkdir()

    exit_code = entrypoint(["verify", str(pack / "manifest.json"), str(recordings)])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert captured.out == "Verification failed: 0/1 required line(s) satisfied; 0 extra WAV(s).\n"
    assert captured.err == ""
