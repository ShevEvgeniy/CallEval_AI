# Node Task: anonymization-opf-experiment

## Context

CallEval AI currently uses deterministic Russian anonymization as the default backend.

There is an experimental local OpenAI Privacy Filter (OPF) checkpoint outside the repository:

`C:\Users\shive\.opf\privacy_filter\original`

This node must keep OPF separate from the deterministic default pipeline. OPF may be added only as an optional explicit backend for experiments.

## Branch

Use branch:

`codex/node-anonymization-opf-experiment`

## Goal

Formalize the optional OPF anonymization backend experiment without changing default anonymization behavior.

## Required Work

- Add or refine an optional anonymization backend selector.
- Keep deterministic anonymization as the default when no environment variable or explicit backend is provided.
- Enable OPF only explicitly, for example:

```powershell
$env:CALLEVAL_ANONYMIZATION_BACKEND = "opf"
$env:CALLEVAL_OPF_DEVICE = "cpu"
$env:OPF_CHECKPOINT = "C:\Users\shive\.opf\privacy_filter\original"
```

- Keep the OPF checkpoint and model files outside `C:\CallEval_AI`.
- Ensure `.gitignore` protects local external clones or model/checkpoint artifacts.
- Add fake-backend tests that do not require the real OPF package or model.
- Add documentation for:
  - default deterministic behavior;
  - optional OPF setup;
  - local checkpoint path;
  - why OPF is experimental;
  - observed behavior differences, such as wider masking spans.
- Do not make OPF a dependency for API, UI, ASR quality report CLI, or automated tests.
- Preserve normal UTF-8 Russian Cyrillic in docs and tests.

## Suggested Files

You may create or update:

- `src/calleval_ai/anonymization.py`
- `tests/test_anonymization.py`
- `.gitignore`
- `docs/anonymization.md`
- `docs/privacy_filter_checkpoint.md`
- `prompts/master.md`
- `tasks/reports/node_anonymization_opf_experiment_report.md`

Keep changes narrow and clearly experimental.

## Acceptance Criteria

- Default deterministic anonymization behavior remains unchanged.
- OPF is selected only through explicit backend argument or environment variable.
- Tests pass without installing OPF or downloading the model.
- A fake OPF test confirms mapping into existing `PiiEntity` output.
- Invalid backend names fail clearly.
- Real OPF smoke test is documented as manual/local verification if available.
- No OPF checkpoint/model files are added to Git.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_anonymization_opf_experiment_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- real OPF smoke test result or blocker;
- risks / open questions;
- recommended next node.
