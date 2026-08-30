"""Build the complete, reproducible BoothDiff release asset set."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import tempfile
import wave
import zipfile
from pathlib import Path

from boothdiff import __version__
from boothdiff.compare import compare_scripts
from boothdiff.pack import AudioPolicy, write_pack
from boothdiff.script import read_script

ROOT = Path(__file__).parents[1]
RELEASE_EPOCH = "1788048000"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="missing or empty asset directory")
    args = parser.parse_args()
    output: Path = args.out.resolve()
    _require_empty(output)
    output.mkdir(parents=True, exist_ok=True)
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required to build release assets")

    environment = os.environ.copy()
    environment["SOURCE_DATE_EPOCH"] = RELEASE_EPOCH
    subprocess.run(  # noqa: S603 - the executable and arguments are repository-owned
        [
            uv,
            "build",
            "--no-sources",
            "--no-create-gitignore",
            "--out-dir",
            str(output),
            str(ROOT),
        ],
        cwd=ROOT,
        env=environment,
        check=True,
    )

    with tempfile.TemporaryDirectory(prefix="boothdiff-example-") as temporary:
        staging = Path(temporary)
        bundle_root = staging / f"boothdiff-example-v{__version__}"
        inputs = bundle_root / "inputs"
        inputs.mkdir(parents=True)
        shutil.copy2(ROOT / "examples" / "old.csv", inputs / "old.csv")
        shutil.copy2(ROOT / "examples" / "new.csv", inputs / "new.csv")

        comparison = compare_scripts(
            read_script(inputs / "old.csv", role="old"),
            read_script(inputs / "new.csv", role="new"),
        )
        pack = bundle_root / "pack"
        write_pack(comparison, AudioPolicy(48_000, 24, 1), pack)
        recordings = bundle_root / "recordings"
        recordings.mkdir()
        for change in comparison.record:
            _write_example_wav(recordings / f"{change.asset_stem}.wav")
        (bundle_root / "README.txt").write_text(
            f"BoothDiff v{__version__} executable example\n\n"
            "The pack was compiled from inputs/old.csv and inputs/new.csv.\n"
            "Run: boothdiff verify pack/manifest.json recordings\n",
            encoding="utf-8",
            newline="\n",
        )
        _write_deterministic_zip(bundle_root, output / f"boothdiff-example-v{__version__}.zip")

    assets = sorted(path for path in output.iterdir() if path.is_file())
    checksum_lines = [f"{_sha256(path)}  {path.name}" for path in assets]
    (output / "SHA256SUMS").write_text(
        "\n".join(checksum_lines) + "\n", encoding="ascii", newline="\n"
    )
    print(f"Built {len(assets) + 1} release asset(s) in {output}")
    return 0


def _require_empty(output: Path) -> None:
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise SystemExit(f"release output must be a missing or empty directory: {output}")


def _write_example_wav(path: Path) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(3)
        handle.setframerate(48_000)
        handle.writeframes(b"\x00" * 24)


def _write_deterministic_zip(root: Path, destination: Path) -> None:
    with zipfile.ZipFile(destination, "w") as archive:
        for path in sorted(item for item in root.rglob("*") if item.is_file()):
            relative = path.relative_to(root.parent).as_posix()
            info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(
                info,
                path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
