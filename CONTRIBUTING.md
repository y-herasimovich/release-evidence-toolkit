# Contributing

Read AGENTS.md and the security model first. Use Python 3.12+ and a project-local
virtual environment. Never bring unrelated code, real credentials or customer data
into this independent project. Reports and tests must use synthetic inputs.

```sh
python -m venv .venv
# POSIX:
. .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install --upgrade "pip>=26.2"
python -m pip install -e ".[dev]"
python -m ruff format --check .
python -m ruff check .
python -m mypy
python -m pytest
python -m build
ret --version
```

Optional statement/branch coverage uses the development dependency. Coverage.py
creates the ignored `.ret/coverage` directory on its first run.

```sh
python -m coverage run -m pytest
python -m coverage report
python -m coverage json
```

This measures the pytest process and its threads; spawned Python processes are not
instrumented. A command exercised only in a subprocess can therefore appear uncovered.
See [publication preparation](docs/development/publication-preparation.md) for the
measured baseline, advisory-audit recipe and evidence isolation requirements. Coverage
percentages are observations, not a substitute for meaningful failure tests.

Tests run without network access after dependencies are installed. Pytest uses its
default temporary location for synthetic repositories and artifacts, so a fresh
checkout can run the suite immediately. If a local sandbox requires a workspace
temporary directory, create its parent and pass `--basetemp` explicitly:

```sh
python -c "from pathlib import Path; Path('.ret').mkdir(exist_ok=True)"
python -m pytest --basetemp=.ret/test-temp
```

Pytest replaces the explicit base directory on each run. Reserve it for test data.
Symlink tests may skip if the host lacks link creation privileges. POSIX process-group
tests are POSIX-only.

Keep CLI parsing separate from business logic. Explain schema changes and security
trade-offs in docs/decisions. Add tests for observable failure behavior and update
the relevant specification. Run the synthetic example and verification when touching
execution, integrity, or packaging. Do not claim unexecuted platform CI results.

Do not publish, push, create remotes or
modify global settings without explicit authorization. There is no configured remote
repository in the initial milestone; contribution hosting policy will follow separately.
