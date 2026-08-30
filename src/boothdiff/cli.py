"""Command-line entry point."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from boothdiff import __version__


def entrypoint(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boothdiff")
    parser.add_argument("--version", action="version", version=f"boothdiff {__version__}")
    parser.parse_args(argv)
    parser.error("a command is required")
