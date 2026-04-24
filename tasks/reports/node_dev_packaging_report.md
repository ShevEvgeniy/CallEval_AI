# Node Report: dev-packaging

Branch: `codex/node-dev-packaging`

## Changed files

- `pyproject.toml`
- `requirements-dev.txt`
- `README.md`
- `docs/dev_setup.md`
- `tasks/reports/node_dev_packaging_report.md`

## Implemented work

- Added minimal Python package metadata in `pyproject.toml` using `setuptools` with the existing `src/` layout.
- Added a `dev` extra for the current test workflow and a lightweight optional `vosk` extra for the real offline ASR backend.
- Kept the packaging path editable-install oriented so module entry points work without manual `PYTHONPATH=src`.
- Updated the root README with the verified local setup flow and example module commands.
- Added `docs/dev_setup.md` with the minimal bootstrap, test, CLI, and optional Vosk setup steps.
- Kept the change scoped to developer ergonomics only; no runtime architecture, CI, Docker, or deployment changes were added.

## Editable install command used

```powershell
.venv\Scripts\python.exe -m pip install wheel
.venv\Scripts\python.exe -m pip install --no-build-isolation -r requirements-dev.txt
```

## Verification commands and results

```powershell
.venv\Scripts\python.exe -m pip install wheel
```

Result: succeeded; `wheel 0.47.0` was present in the active virtual environment.

```powershell
.venv\Scripts\python.exe -m pip install --no-build-isolation -r requirements-dev.txt
```

Result: succeeded; editable wheel for `calleval-ai 0.1.0` was built and installed.

```powershell
.venv\Scripts\python.exe -m calleval_ai.asr_quality_report --help
```

Result: succeeded; help text printed without any `PYTHONPATH` setup.

```powershell
.venv\Scripts\python.exe -m calleval_ai.anonymization_eval --help
```

Result: succeeded; help text printed without any `PYTHONPATH` setup.

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Result: succeeded; `109 passed`.

## Example module command run without `PYTHONPATH`

```powershell
.venv\Scripts\python.exe -m calleval_ai.asr_quality_report --help
```

## Risks / open questions

- The verified local toolchain needed `wheel` installed in the active virtual environment before the editable install path worked cleanly with `--no-build-isolation`.
- The documented flow is reliable for the current environment, but a later cleanup node could revisit whether newer packaging tooling would allow dropping the explicit `wheel` bootstrap step.
- `tests/conftest.py` still adds `src/` to `sys.path`, which remains useful for direct test runs before installation; this node did not change that fallback behavior.

## Recommended next node

- `node/result-history-export`: add a narrow export/history path for generated evaluation results now that setup and repeatable local execution are less fragile.
