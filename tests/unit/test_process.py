import os
import sys
from pathlib import Path

import pytest

from ret.execution.process import run_process


def test_argv_is_not_shell_interpreted(tmp_path: Path) -> None:
    payload = "; echo unsafe > marker"
    result = run_process(
        [sys.executable, "-c", "import sys; print(sys.argv[1])", payload], tmp_path, 5, capture=True
    )
    assert result.status == "passed"
    assert result.stdout.strip() == payload
    assert not (tmp_path / "marker").exists()


def test_capture_is_bounded_and_both_streams_are_drained(tmp_path: Path) -> None:
    result = run_process(
        [
            sys.executable,
            "-c",
            "import sys; sys.stdout.write('a'*3000000); sys.stderr.write('b'*3000000)",
        ],
        tmp_path,
        5,
        capture=True,
        limit=1024,
    )
    assert result.status == "passed"
    assert len(result.stdout) == len(result.stderr) == 1024
    assert result.truncated


def test_output_is_discarded_by_default(tmp_path: Path) -> None:
    result = run_process([sys.executable, "-c", "print('synthetic output')"], tmp_path, 5)
    assert result.status == "passed"
    assert result.stdout is result.stderr is None


def test_subprocess_environment_omits_arbitrary_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RET_SYNTHETIC_SECRET", "synthetic-no-real-secret")
    result = run_process(
        [sys.executable, "-c", "import os; print('RET_SYNTHETIC_SECRET' in os.environ)"],
        tmp_path,
        5,
        capture=True,
    )
    assert result.stdout.strip() == "False"


@pytest.mark.parametrize(
    ("argv", "status", "code"),
    [
        ([sys.executable, "-c", "raise SystemExit(7)"], "failed", 7),
        (["ret-synthetic-nonexistent-executable-9d781"], "error", None),
    ],
)
def test_nonzero_and_missing_executable(
    tmp_path: Path, argv: list[str], status: str, code: int | None
) -> None:
    result = run_process(argv, tmp_path, 5)
    assert result.status == status
    assert result.exit_code == code


def test_timeout_terminates_process(tmp_path: Path) -> None:
    result = run_process([sys.executable, "-c", "import time; time.sleep(20)"], tmp_path, 1)
    assert result.status == "timed_out"
    assert result.exit_code is not None


@pytest.mark.skipif(os.name != "posix", reason="POSIX process-group behavior")
def test_descendant_inheriting_output_cannot_hang_ret(tmp_path: Path) -> None:
    result = run_process(
        [
            sys.executable,
            "-c",
            "import subprocess, sys; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])",
        ],
        tmp_path,
        5,
        capture=True,
    )
    assert result.status == "passed"


def test_keyboard_interrupt_cancels_child(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    original = subprocess.Popen.wait
    interrupted = False

    def interrupt_once(self, *args, **kwargs):
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            raise KeyboardInterrupt
        return original(self, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "wait", interrupt_once)
    assert (
        run_process([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, 5).status
        == "cancelled"
    )


@pytest.mark.skipif(os.name != "nt", reason="Windows batch-file resolution")
def test_windows_batch_files_cannot_be_implicitly_shell_executed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    batch = tmp_path / "synthetic-tool.cmd"
    batch.write_text("@echo unsafe>marker\n", encoding="utf-8")
    monkeypatch.setenv("PATH", str(tmp_path))
    for executable in [str(batch), "synthetic-tool"]:
        result = run_process([executable], tmp_path, 5)
        assert result.status == "error"
        assert result.error_code == "batch_file_unsupported"
    assert not (tmp_path / "marker").exists()
