from __future__ import annotations

import json
import wave
from pathlib import Path

import pytest

from boothdiff.compare import compare_scripts
from boothdiff.pack import AudioPolicy, write_pack
from boothdiff.script import DialogueLine, Script
from boothdiff.verify import ManifestError, verify_recordings


def make_pack(tmp_path: Path) -> tuple[Path, str]:
    old = Script(lines=())
    new = Script(
        lines=(
            DialogueLine(
                line_id="hero/001",
                actor="Hero",
                text="Move.",
                scene="one",
                direction="",
                pronunciation="",
                locale="en-US",
                supersedes="",
            ),
        )
    )
    output = tmp_path / "pack"
    write_pack(compare_scripts(old, new), AudioPolicy(48_000, 24, 1), output)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    return output / "manifest.json", manifest["record"][0]["asset_stem"]


def write_wav(
    path: Path,
    *,
    sample_rate: int = 48_000,
    bit_depth: int = 24,
    channels: int = 1,
    frames: int = 8,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(bit_depth // 8)
        handle.setframerate(sample_rate)
        handle.writeframes(b"\x00" * channels * (bit_depth // 8) * frames)


def test_verify_accepts_base_and_numbered_takes_and_reports_extras(tmp_path: Path) -> None:
    manifest, stem = make_pack(tmp_path)
    recordings = tmp_path / "recordings"
    write_wav(recordings / f"{stem.upper()}.WAV")
    write_wav(recordings / "takes" / f"{stem}__take-2.wav")
    write_wav(recordings / "unrelated.wav")

    report = verify_recordings(manifest, recordings)

    assert report.passed
    assert report.required_count == 1
    assert report.satisfied_count == 1
    assert report.items[0].valid_files == (
        f"{stem.upper()}.WAV",
        f"takes/{stem}__take-2.wav",
    )
    assert report.items[0].invalid_files == ()
    assert report.extras == ("unrelated.wav",)


def test_verify_fails_for_missing_recording(tmp_path: Path) -> None:
    manifest, stem = make_pack(tmp_path)
    recordings = tmp_path / "recordings"
    recordings.mkdir()

    report = verify_recordings(manifest, recordings)

    assert not report.passed
    assert report.items[0].asset_stem == stem
    assert report.items[0].status == "missing"


def test_verify_fails_for_wrong_policy_and_corrupt_matching_take(tmp_path: Path) -> None:
    manifest, stem = make_pack(tmp_path)
    recordings = tmp_path / "recordings"
    write_wav(recordings / f"{stem}.wav", sample_rate=44_100, bit_depth=16, channels=2)
    corrupt = recordings / f"{stem}__take-1.wav"
    corrupt.write_bytes(b"not a wave")

    report = verify_recordings(manifest, recordings)

    assert not report.passed
    assert report.items[0].valid_files == ()
    invalid = report.items[0].invalid_files
    assert invalid[0].problems == (
        "sample rate 44100 != 48000",
        "bit depth 16 != 24",
        "channels 2 != 1",
    )
    assert invalid[1].problems == ("unreadable PCM WAV",)


def test_verify_fails_when_one_of_multiple_matching_takes_is_invalid(tmp_path: Path) -> None:
    manifest, stem = make_pack(tmp_path)
    recordings = tmp_path / "recordings"
    write_wav(recordings / f"{stem}.wav")
    write_wav(recordings / f"{stem}__take-3.wav", frames=0)

    report = verify_recordings(manifest, recordings)

    assert not report.passed
    assert report.items[0].valid_files == (f"{stem}.wav",)
    assert report.items[0].invalid_files[0].problems == ("frame count is zero",)


@pytest.mark.parametrize(
    "manifest",
    [
        {},
        {
            "schema_version": True,
            "audio_policy": {"sample_rate": 48_000, "bit_depth": 24, "channels": 1},
            "record": [],
        },
        {"schema_version": 2, "audio_policy": {}, "record": []},
        {
            "schema_version": 1,
            "audio_policy": {"sample_rate": 48_000, "bit_depth": 24, "channels": 1},
            "record": [
                {"line_id": "one", "asset_stem": "same"},
                {"line_id": "two", "asset_stem": "same"},
            ],
        },
    ],
)
def test_verify_rejects_invalid_manifest(tmp_path: Path, manifest: object) -> None:
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    recordings = tmp_path / "recordings"
    recordings.mkdir()

    with pytest.raises(ManifestError):
        verify_recordings(manifest_path, recordings)


def test_verify_rejects_missing_recordings_directory(tmp_path: Path) -> None:
    manifest, _ = make_pack(tmp_path)

    with pytest.raises(ManifestError, match="recordings directory does not exist"):
        verify_recordings(manifest, tmp_path / "missing")
