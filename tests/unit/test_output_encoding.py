"""Capture encodings are explicit; invalid bytes remain visible and disclosed."""

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from ret.checks import run_check
from ret.config import CommandCheck
from ret.execution.process import run_process


def test_python_child_unicode_output_has_a_local_utf8_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTHONIOENCODING", "ascii")
    expected = "Za\u017c\u00f3\u0142\u0107 \U0001f642 \u6f22\u5b57"
    result = run_process(
        [sys.executable, "-c", f"print({expected!r},end='')"], tmp_path, 5, capture=True
    )
    assert result.status == "passed", result.stderr
    assert result.stdout == expected
    assert not result.truncated


def test_explicit_legacy_output_encoding_decodes_a_real_command(tmp_path: Path) -> None:
    expected = "\u0421\u0438\u043d\u0442\u0435\u0442\u0438\u043a\u0430"
    check = CommandCheck(
        id="legacy",
        type="command",
        capture_output=True,
        output_encoding="cp1251",
        command=[
            sys.executable,
            "-c",
            f"import sys; sys.stdout.buffer.write({expected.encode('cp1251')!r})",
        ],
    )
    result = run_check(check, tmp_path, "0.1.0", ".ret/evidence")
    assert result.status == "passed" and result.exit_code == 0
    assert result.stdout == expected


def test_invalid_bytes_are_escaped_without_silent_loss_and_disclosed(tmp_path: Path) -> None:
    check = CommandCheck(
        id="bytes",
        type="command",
        capture_output=True,
        command=[sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'ok\\xff\\x80')"],
    )
    result = run_check(check, tmp_path, "0.1.0", ".ret/evidence")
    assert result.status == "passed"
    assert result.stdout == "ok\\xff\\x80"
    assert "decoding" in result.summary.lower() and "escape" in result.summary.lower()


def test_capture_cutoff_inside_a_utf8_character_is_explicit(tmp_path: Path) -> None:
    check = CommandCheck(
        id="cutoff",
        type="command",
        capture_output=True,
        max_output_bytes=2,
        command=[
            sys.executable,
            "-c",
            "import sys; sys.stdout.buffer.write(b'\\xf0\\x9f\\x99\\x82')",
        ],
    )
    result = run_check(check, tmp_path, "0.1.0", ".ret/evidence")
    assert result.status == "passed" and result.output_truncated
    assert result.stdout == "\\xf0\\x9f"
    assert "truncated" in result.summary.lower() and "decoding" in result.summary.lower()


@pytest.mark.parametrize("encoding", ["synthetic-private-codec", "base64_codec", "rot_13"])
def test_unsupported_output_encodings_fail_configuration_validation(encoding: str) -> None:
    with pytest.raises(ValidationError):
        CommandCheck(id="codec", type="command", command=["synthetic"], output_encoding=encoding)
