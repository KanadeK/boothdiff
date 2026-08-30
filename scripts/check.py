"""Run BoothDiff's release-equivalent quality and installed-use gate."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import wave
import zipfile
from pathlib import Path

from boothdiff import __version__

ROOT = Path(__file__).parents[1]


def main() -> int:
    commands = (
        [sys.executable, "-m", "ruff", "format", "--check", "."],
        [sys.executable, "-m", "ruff", "check", "."],
        [sys.executable, "-m", "mypy"],
        [
            sys.executable,
            "-m",
            "pytest",
            "--cov=boothdiff",
            "--cov-branch",
            "--cov-report=term-missing",
            "--basetemp",
            str(ROOT / ".test-tmp"),
            "-q",
        ],
    )
    for command in commands:
        _run(command, cwd=ROOT)
    _audit_locked_dependencies()

    with tempfile.TemporaryDirectory(prefix="boothdiff-check-") as temporary:
        workspace = Path(temporary)
        release = workspace / "release"
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_release.py"), "--out", str(release)],
            cwd=ROOT,
        )
        wheel, source = _inspect_release_assets(release)

        environment = workspace / "environment"
        _run([sys.executable, "-m", "venv", str(environment)], cwd=workspace)
        isolated_python = (
            environment / "Scripts" / "python.exe"
            if os.name == "nt"
            else environment / "bin" / "python"
        )
        _run(
            [
                str(isolated_python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-deps",
                str(wheel),
            ],
            cwd=workspace,
        )
        sandbox = workspace / "outside-source-tree"
        sandbox.mkdir()
        _run(
            [str(isolated_python), "-m", "boothdiff", "--version"],
            cwd=sandbox,
            expected_output=f"boothdiff {__version__}\n",
        )

        pack = workspace / "installed-pack"
        _run(
            [
                str(isolated_python),
                "-m",
                "boothdiff",
                "compile",
                str(ROOT / "examples" / "old.csv"),
                str(ROOT / "examples" / "new.csv"),
                "--out",
                str(pack),
            ],
            cwd=sandbox,
        )
        recordings = workspace / "recordings"
        recordings.mkdir()
        manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
        for item in manifest["record"]:
            _write_wav(recordings / f"{item['asset_stem']}.wav")
        _run(
            [
                str(isolated_python),
                "-m",
                "boothdiff",
                "verify",
                str(pack / "manifest.json"),
                str(recordings),
            ],
            cwd=sandbox,
        )
        empty_recordings = workspace / "empty-recordings"
        empty_recordings.mkdir()
        _run(
            [
                str(isolated_python),
                "-m",
                "boothdiff",
                "verify",
                str(pack / "manifest.json"),
                str(empty_recordings),
            ],
            cwd=sandbox,
            expected_exit=1,
        )
        print(f"Inspected source archive: {source.name}")

    print("BoothDiff release gate passed")
    return 0


def _audit_locked_dependencies() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required to audit locked dependencies")
    with tempfile.TemporaryDirectory(prefix="boothdiff-audit-") as temporary:
        requirements = Path(temporary) / "requirements.txt"
        _run(
            [
                uv,
                "export",
                "--quiet",
                "--locked",
                "--all-groups",
                "--no-emit-project",
                "--no-annotate",
                "--no-header",
                "--output-file",
                str(requirements),
            ],
            cwd=ROOT,
        )
        _run(
            [
                sys.executable,
                "-m",
                "pip_audit",
                "--requirement",
                str(requirements),
                "--require-hashes",
                "--disable-pip",
                "--strict",
                "--progress-spinner",
                "off",
                "--cache-dir",
                str(ROOT / ".uv-cache" / "pip-audit"),
            ],
            cwd=ROOT,
        )


def _run(
    command: list[str],
    *,
    cwd: Path,
    expected_exit: int = 0,
    expected_output: str | None = None,
) -> None:
    print(f"> {' '.join(command)}", flush=True)
    completed = subprocess.run(  # noqa: S603 - callers supply repository-owned commands
        command, cwd=cwd, text=True, capture_output=True, check=False
    )
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    if completed.returncode != expected_exit:
        rendered = " ".join(command)
        raise SystemExit(
            f"command returned {completed.returncode}, expected {expected_exit}: {rendered}"
        )
    if expected_output is not None and completed.stdout != expected_output:
        raise SystemExit(f"unexpected command output: {completed.stdout!r}")


def _inspect_release_assets(release: Path) -> tuple[Path, Path]:
    wheel = release / f"boothdiff-{__version__}-py3-none-any.whl"
    source = release / f"boothdiff-{__version__}.tar.gz"
    example = release / f"boothdiff-example-v{__version__}.zip"
    expected = {wheel.name, source.name, example.name, "SHA256SUMS"}
    actual = {path.name for path in release.iterdir()}
    if actual != expected:
        raise SystemExit(
            f"release assets differ: expected {sorted(expected)}, got {sorted(actual)}"
        )

    with zipfile.ZipFile(wheel) as archive:
        wheel_names = set(archive.namelist())
    if "boothdiff/cli.py" not in wheel_names:
        raise SystemExit("wheel does not contain boothdiff/cli.py")
    with tarfile.open(source, "r:gz") as archive:
        source_names = set(archive.getnames())
    if f"boothdiff-{__version__}/src/boothdiff/cli.py" not in source_names:
        raise SystemExit("source archive does not contain src/boothdiff/cli.py")
    with zipfile.ZipFile(example) as archive:
        example_names = set(archive.namelist())
    prefix = f"boothdiff-example-v{__version__}"
    required_example = {
        f"{prefix}/inputs/old.csv",
        f"{prefix}/inputs/new.csv",
        f"{prefix}/pack/manifest.json",
    }
    if not required_example.issubset(example_names):
        raise SystemExit("example archive is missing required content")
    if not any(name.startswith(f"{prefix}/recordings/") for name in example_names):
        raise SystemExit("example archive contains no recordings")
    return wheel, source


def _write_wav(path: Path) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(3)
        handle.setframerate(48_000)
        handle.writeframes(b"\x00" * 24)


if __name__ == "__main__":
    raise SystemExit(main())
