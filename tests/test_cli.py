from __future__ import annotations

import pytest

from boothdiff.cli import entrypoint


def test_version_prints_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        entrypoint(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out == "boothdiff 0.1.0\n"
