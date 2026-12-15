"""Run real CLI processes with legacy stream settings, not a forced-UTF8 suite."""

import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest


@pytest.mark.parametrize("format", ["json", "markdown"])
@pytest.mark.parametrize("mode", ["legacy-stream", "explicit-utf8"])
def test_unicode_reports_are_utf8_even_with_legacy_redirected_streams(
    project: Path, bundle: Path, format: str, mode: str
) -> None:
    payload = "Za\u017c\u00f3\u0142\u0107 \U0001f642 \u6f22\u5b57\x1b[2J\x9b"
    evidence_file = bundle / "evidence.json"
    data = json.loads(evidence_file.read_text(encoding="utf-8"))
    data["project"]["name"] = payload
    evidence_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")
    before = {path.name: path.read_bytes() for path in bundle.iterdir()}
    arguments = ["report", str(bundle), "--format", format]
    if mode == "legacy-stream":
        wrapper = (
            "import sys; sys.stdout.reconfigure(encoding='cp1251',errors='strict'); "
            "sys.stderr.reconfigure(encoding='ascii',errors='strict'); "
            f"sys.argv=['ret',*{arguments!r}]; from ret.cli import app; app()"
        )
        command = [sys.executable, "-c", wrapper]
    else:
        command = [sys.executable, "-X", "utf8", "-m", "ret", *arguments]
    result = subprocess.run(command, cwd=project, capture_output=True, timeout=15)
    assert result.returncode == 0, result.stderr
    rendered = result.stdout.decode("utf-8")
    assert "Za\u017c\u00f3\u0142\u0107 \U0001f642 \u6f22\u5b57" in rendered
    assert "\x1b" not in rendered and "\x9b" not in rendered
    if format == "json":
        assert json.loads(rendered) == data
    assert not result.stderr
    assert {path.name: path.read_bytes() for path in bundle.iterdir()} == before


@pytest.mark.parametrize("argument", ["unknown-\u03c0", "--unknown-\u03c0"])
@pytest.mark.parametrize("entry", ["module", "console"])
def test_unicode_top_level_usage_errors_are_utf8_before_parsing(
    tmp_path: Path, argument: str, entry: str
) -> None:
    environment = dict(os.environ)
    environment["PYTHONIOENCODING"] = "ascii:strict"
    if entry == "module":
        command = [sys.executable, "-m", "ret", argument]
    else:
        scripts_dir = Path(sysconfig.get_path("scripts")).resolve()
        launcher = scripts_dir / ("ret.exe" if os.name == "nt" else "ret")
        assert launcher.is_file(), f"Missing installed {launcher.name} in the scripts directory"
        executable = launcher.resolve()
        assert executable.parent == scripts_dir, "RET launcher is outside the scripts directory"
        command = [str(executable), argument]
    result = subprocess.run(command, cwd=tmp_path, env=environment, capture_output=True, timeout=15)
    assert result.returncode == 2, result.stderr
    error = result.stderr.decode("utf-8")
    assert "Error" in error and "Traceback" not in error
    assert "\u03c0" in error
