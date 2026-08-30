"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from boothdiff import __version__
from boothdiff.compare import ComparisonError, compare_scripts
from boothdiff.pack import AudioPolicy, PackWriteError, write_pack
from boothdiff.script import ScriptInputError, read_script
from boothdiff.verify import ManifestError, verify_recordings


def entrypoint(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="boothdiff",
        description="Compile dialogue revisions and verify delivered PCM WAV files.",
    )
    parser.add_argument("--version", action="version", version=f"boothdiff {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    compile_parser = commands.add_parser("compile", help="compile a voice pickup delivery pack")
    compile_parser.add_argument("old", type=Path, help="approved previous dialogue CSV")
    compile_parser.add_argument("new", type=Path, help="approved current dialogue CSV")
    compile_parser.add_argument(
        "--out", type=Path, required=True, help="missing or empty output directory"
    )
    compile_parser.add_argument("--sample-rate", type=_positive_int, default=48_000)
    compile_parser.add_argument("--bit-depth", type=int, choices=(8, 16, 24, 32), default=24)
    compile_parser.add_argument("--channels", type=_positive_int, default=1)
    compile_parser.add_argument(
        "--fail-on-pickups",
        action="store_true",
        help="return 1 after compiling when recording work exists",
    )

    verify_parser = commands.add_parser("verify", help="verify delivered WAV files against a pack")
    verify_parser.add_argument("manifest", type=Path, help="pack manifest.json")
    verify_parser.add_argument("recordings", type=Path, help="recordings directory")
    verify_parser.add_argument("--json", type=Path, dest="json_report", help="write a JSON report")

    args = parser.parse_args(argv)
    if args.command == "compile":
        return _compile(args)
    return _verify(args)


def _compile(args: argparse.Namespace) -> int:
    try:
        old = read_script(args.old, role="old")
        new = read_script(args.new, role="new")
        comparison = compare_scripts(old, new)
        write_pack(
            comparison,
            AudioPolicy(args.sample_rate, args.bit_depth, args.channels),
            args.out,
        )
    except (ComparisonError, OSError, PackWriteError, ScriptInputError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    pickup_count = len(comparison.record)
    print(f"Compiled {pickup_count} pickup(s) to {args.out}")
    return 1 if args.fail_on_pickups and pickup_count else 0


def _verify(args: argparse.Namespace) -> int:
    try:
        report = verify_recordings(args.manifest, args.recordings)
        if args.json_report is not None:
            args.json_report.write_text(
                json.dumps(report.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
    except (ManifestError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    outcome = "passed" if report.passed else "failed"
    print(
        f"Verification {outcome}: {report.satisfied_count}/{report.required_count} "
        f"required line(s) satisfied; {len(report.extras)} extra WAV(s)."
    )
    return 0 if report.passed else 1


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed
