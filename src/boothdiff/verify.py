"""Verify delivered PCM WAV files against a BoothDiff manifest."""

from __future__ import annotations

import json
import re
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ManifestError(ValueError):
    """A manifest or recordings location violates the verification contract."""


@dataclass(frozen=True, slots=True)
class InvalidRecording:
    path: str
    problems: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"path": self.path, "problems": list(self.problems)}


@dataclass(frozen=True, slots=True)
class VerificationItem:
    line_id: str
    asset_stem: str
    valid_files: tuple[str, ...]
    invalid_files: tuple[InvalidRecording, ...]

    @property
    def status(self) -> str:
        if self.invalid_files:
            return "invalid"
        if self.valid_files:
            return "valid"
        return "missing"

    def to_dict(self) -> dict[str, object]:
        return {
            "line_id": self.line_id,
            "asset_stem": self.asset_stem,
            "status": self.status,
            "valid_files": list(self.valid_files),
            "invalid_files": [item.to_dict() for item in self.invalid_files],
        }


@dataclass(frozen=True, slots=True)
class VerificationReport:
    items: tuple[VerificationItem, ...]
    extras: tuple[str, ...]

    @property
    def required_count(self) -> int:
        return len(self.items)

    @property
    def satisfied_count(self) -> int:
        return sum(item.status == "valid" for item in self.items)

    @property
    def passed(self) -> bool:
        return self.satisfied_count == self.required_count

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "required": self.required_count,
            "satisfied": self.satisfied_count,
            "items": [item.to_dict() for item in self.items],
            "extras": list(self.extras),
        }


@dataclass(frozen=True, slots=True)
class _ManifestRecord:
    line_id: str
    asset_stem: str


@dataclass(frozen=True, slots=True)
class _Manifest:
    sample_rate: int
    bit_depth: int
    channels: int
    records: tuple[_ManifestRecord, ...]


def verify_recordings(manifest_path: Path, recordings: Path) -> VerificationReport:
    """Inspect every matching WAV and report technical delivery completeness."""

    manifest = _read_manifest(manifest_path)
    if not recordings.is_dir():
        raise ManifestError(f"recordings directory does not exist: {recordings}")

    wav_files = sorted(
        (
            path
            for path in recordings.rglob("*")
            if path.is_file() and path.suffix.lower() == ".wav"
        ),
        key=lambda path: (_relative(path, recordings).casefold(), _relative(path, recordings)),
    )
    matched_paths: set[Path] = set()
    items: list[VerificationItem] = []
    for record in manifest.records:
        pattern = re.compile(
            rf"^{re.escape(record.asset_stem)}(?:__take-[1-9][0-9]*)?\.wav$",
            re.IGNORECASE,
        )
        matches = [path for path in wav_files if pattern.fullmatch(path.name)]
        matched_paths.update(matches)
        valid: list[str] = []
        invalid: list[InvalidRecording] = []
        for path in matches:
            relative = _relative(path, recordings)
            problems = _inspect_wav(path, manifest)
            if problems:
                invalid.append(InvalidRecording(relative, problems))
            else:
                valid.append(relative)
        items.append(
            VerificationItem(
                line_id=record.line_id,
                asset_stem=record.asset_stem,
                valid_files=tuple(valid),
                invalid_files=tuple(invalid),
            )
        )

    extras = tuple(_relative(path, recordings) for path in wav_files if path not in matched_paths)
    return VerificationReport(items=tuple(items), extras=extras)


def _read_manifest(path: Path) -> _Manifest:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ManifestError(f"cannot read manifest: {path}") from error
    if not isinstance(raw, dict):
        raise ManifestError("manifest schema_version must be 1")
    schema_version = raw.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version != 1
    ):
        raise ManifestError("manifest schema_version must be 1")

    policy = raw.get("audio_policy")
    if not isinstance(policy, dict):
        raise ManifestError("manifest audio_policy must be an object")
    sample_rate = _positive_int(policy, "sample_rate")
    bit_depth = _positive_int(policy, "bit_depth")
    channels = _positive_int(policy, "channels")
    if bit_depth not in {8, 16, 24, 32}:
        raise ManifestError("manifest bit_depth must be 8, 16, 24, or 32")

    raw_records = raw.get("record")
    if not isinstance(raw_records, list):
        raise ManifestError("manifest record must be an array")
    records: list[_ManifestRecord] = []
    seen_line_ids: set[str] = set()
    seen_stems: set[str] = set()
    for index, item in enumerate(raw_records):
        if not isinstance(item, dict):
            raise ManifestError(f"manifest record {index} must be an object")
        line_id = _nonempty_string(item, "line_id", index)
        stem = _nonempty_string(item, "asset_stem", index)
        if not re.fullmatch(r"[a-z0-9-]{1,64}", stem):
            raise ManifestError(f"manifest record {index} has invalid asset_stem")
        if line_id in seen_line_ids:
            raise ManifestError(f"manifest has duplicate line_id: {line_id}")
        folded_stem = stem.casefold()
        if folded_stem in seen_stems:
            raise ManifestError(f"manifest has duplicate asset_stem: {stem}")
        seen_line_ids.add(line_id)
        seen_stems.add(folded_stem)
        records.append(_ManifestRecord(line_id, stem))
    return _Manifest(sample_rate, bit_depth, channels, tuple(records))


def _positive_int(container: dict[str, Any], key: str) -> int:
    value = container.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ManifestError(f"manifest {key} must be a positive integer")
    return value


def _nonempty_string(container: dict[str, Any], key: str, index: int) -> str:
    value = container.get(key)
    if not isinstance(value, str) or not value:
        raise ManifestError(f"manifest record {index} {key} must be a non-empty string")
    return value


def _inspect_wav(path: Path, manifest: _Manifest) -> tuple[str, ...]:
    try:
        with wave.open(str(path), "rb") as handle:
            if handle.getcomptype() != "NONE":
                return ("WAV compression is not PCM",)
            sample_rate = handle.getframerate()
            bit_depth = handle.getsampwidth() * 8
            channels = handle.getnchannels()
            frame_count = handle.getnframes()
    except (EOFError, OSError, wave.Error):
        return ("unreadable PCM WAV",)

    problems: list[str] = []
    if sample_rate != manifest.sample_rate:
        problems.append(f"sample rate {sample_rate} != {manifest.sample_rate}")
    if bit_depth != manifest.bit_depth:
        problems.append(f"bit depth {bit_depth} != {manifest.bit_depth}")
    if channels != manifest.channels:
        problems.append(f"channels {channels} != {manifest.channels}")
    if frame_count == 0:
        problems.append("frame count is zero")
    return tuple(problems)


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()
