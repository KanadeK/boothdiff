from __future__ import annotations

import json
import wave
from pathlib import Path

from boothdiff.compare import compare_scripts
from boothdiff.pack import AudioPolicy, write_pack
from boothdiff.script import read_script
from boothdiff.verify import verify_recordings

ROOT = Path(__file__).parents[1]


def test_reviewed_example_compiles_and_valid_audio_delivery_passes(tmp_path: Path) -> None:
    comparison = compare_scripts(
        read_script(ROOT / "examples" / "old.csv", role="old"),
        read_script(ROOT / "examples" / "new.csv", role="new"),
    )
    pack = tmp_path / "pack"
    write_pack(comparison, AudioPolicy(48_000, 24, 1), pack)

    assert (pack / "summary.md").read_bytes() == (
        ROOT / "examples" / "expected-summary.md"
    ).read_bytes()
    manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["summary"] == {
        "notes": 1,
        "record": 2,
        "retire": 1,
        "reuse": 1,
        "unchanged": 1,
    }

    recordings = tmp_path / "recordings"
    recordings.mkdir()
    for item in manifest["record"]:
        path = recordings / f"{item['asset_stem']}.wav"
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(3)
            handle.setframerate(48_000)
            handle.writeframes(b"\x00" * 24)

    report = verify_recordings(pack / "manifest.json", recordings)
    assert report.passed
    assert report.satisfied_count == 2
