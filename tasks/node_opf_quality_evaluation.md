# Node Task: opf-quality-evaluation

## Context

CallEval AI now supports two anonymization paths:

- deterministic anonymization as the default backend;
- optional OpenAI Privacy Filter (OPF) as an explicit experimental backend.

The next step is not to promote OPF immediately, but to compare its practical behavior against the deterministic backend on an approved text-only sample set.

This node must stay evaluation-focused. It must not make OPF the default backend.

## Branch

Use branch:

`codex/node-opf-quality-evaluation`

## Goal

Create a repeatable comparison workflow for deterministic anonymization vs OPF on approved text samples, and document the observed tradeoffs.

## Required Work

- Add a small approved text-only comparison sample set for anonymization evaluation.
- Use safe synthetic or already-approved text only. Do not add private customer transcripts.
- For each sample, record:
  - sample id;
  - raw text path;
  - expected privacy observations or notes;
  - why the sample matters, for example: phone masking, conservative name masking, broader span masking, address masking.
- Add a deterministic comparison helper or report command that:
  - runs the deterministic backend;
  - optionally runs OPF when explicitly requested and locally available;
  - emits structured side-by-side results;
  - highlights masking differences in a readable way.
- The default automated tests must not require OPF, the OPF package, or the local checkpoint.
- Add tests for the comparison/report path using fake OPF behavior where needed.
- Update docs with:
  - how to run deterministic-only comparison;
  - how to run comparison with OPF enabled locally;
  - what kinds of differences should be reviewed manually.
- Keep OPF experimental and default anonymization unchanged.

## Suggested Files

You may create or update:

- `src/calleval_ai/anonymization_eval.py`
- `tests/test_anonymization_eval.py`
- `data/anonymization_eval_samples/`
- `docs/anonymization.md`
- `docs/privacy_filter_checkpoint.md`
- `tasks/reports/node_opf_quality_evaluation_report.md`

Keep changes narrow and dependency-light.

## Acceptance Criteria

- A committed approved text-only anonymization evaluation sample set exists.
- A deterministic comparison/report path exists for sample evaluation.
- OPF can be included only explicitly in local/manual mode.
- Automated tests pass without OPF installed.
- The full test suite passes:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

- No private transcripts, model files, or checkpoints are added to Git.
- No mojibake appears in modified Russian text.

## Report File

At the end, write the Node report to:

`C:\CallEval_AI\tasks\reports\node_opf_quality_evaluation_report.md`

The report must include:

- changed files;
- implemented work;
- exact verification commands and results;
- deterministic-only comparison command and output;
- OPF comparison command and output, or blocker if OPF local run was not performed;
- risks / open questions;
- recommendation on whether OPF should remain experimental.
