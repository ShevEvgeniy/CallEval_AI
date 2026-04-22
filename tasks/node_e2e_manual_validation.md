# Node Task: e2e-manual-validation

## Context

CallEval AI now has the accepted local pipeline:

1. text transcript parsing;
2. anonymization;
3. deterministic Russian evaluation;
4. manager report rendering;
5. local API endpoints;
6. sidecar and Vosk transcription paths;
7. local WSGI UI for transcript and audio-path submission.

This node is not a feature-expansion task. Its purpose is to lock a repeatable manual validation path for the current MVP, especially real-audio verification.

## Branch

Use branch:

`codex/node-e2e-manual-validation`

## Goal

Create a short repeatable validation runbook and, where useful, focused tests or scripts that verify the accepted end-to-end MVP flows without changing the core architecture.

## Required Work

- Add a concise manual validation document for:
  - text transcript through UI/API;
  - sidecar transcript through `/evaluate-audio`;
  - real Vosk ASR through `/evaluate-audio` when a local model and audio file are available.
- Include exact PowerShell commands for local checks.
- Include expected success signals for each check.
- Include a mandatory real-audio manual check section:
  - audio file path used;
  - provider used;
  - whether Vosk model path was used;
  - observed transcript quality notes;
  - whether the output reached anonymization, evaluation, and manager report rendering.
- Do not commit private or sensitive audio files.
- Do not add audio recordings to Git.
- Do not redesign API, UI, transcription, anonymization, evaluation, or reporting.
- Preserve normal UTF-8 Russian Cyrillic in all docs, fixtures, and tests.

## Acceptance Criteria

- A documented operator-facing manual validation flow exists.
- The document explains how to run the local UI and how to call API endpoints directly.
- The real-audio check is explicitly included, even if the report says it was blocked by missing local audio/model.
- Existing automated tests still pass with:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- If new tests are added, they must be deterministic and must not depend on private audio files or external network access.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_e2e_manual_validation_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- manual real-audio check result or blocker;
- risks / open questions;
- recommended next node.
