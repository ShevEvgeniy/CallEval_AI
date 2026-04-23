# Development Setup

## Minimal local setup

Use editable install so the `src/` layout works without manual `PYTHONPATH=src` configuration.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install wheel
.venv\Scripts\python.exe -m pip install --no-build-isolation -r requirements-dev.txt
```

`requirements-dev.txt` installs the local package as `-e .[dev]`, which keeps imports live from the working tree and adds the current test dependency set.
The explicit `--no-build-isolation` flag avoids unnecessary isolated-build dependency resolution in the current local toolchain.
Install `wheel` first because the editable build requires it in the active environment with the current pip/setuptools combination.

## Common commands

Run the full test suite:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Run the ASR quality report CLI without `PYTHONPATH`:

```powershell
.venv\Scripts\python.exe -m calleval_ai.asr_quality_report --help
```

Run the anonymization evaluation CLI without `PYTHONPATH`:

```powershell
.venv\Scripts\python.exe -m calleval_ai.anonymization_eval --help
```

## Optional Vosk backend

The accepted packaging path stays lightweight and does not install Vosk by default. If you need the real offline ASR backend, install the optional extra:

```powershell
.venv\Scripts\python.exe -m pip install -e .[dev,vosk]
```

You still need a local `ffmpeg` binary in `PATH` and a Vosk model directory configured for the real transcription provider.
