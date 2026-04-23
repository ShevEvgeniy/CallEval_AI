# Backlog

## Product

- Define the first evaluation checklist for telephone conversations.
- Create sample anonymized transcripts for testing.
- Decide whether the first prototype starts as CLI, notebook, API, or web UI.

## Engineering

- Initialize Python project structure.
- Implement a simple transcript evaluation module.
- Add tests for evaluation scoring.
- Add anonymization module.
- Add structured report format.
- Add `node/dev-packaging-cleanup` later to simplify editable install flow, reduce or remove explicit `wheel` bootstrap, and revisit the need for `--no-build-isolation`.
- Add a follow-up for `result-history-export` to improve non-ASCII `call_id` slug policy so fully Cyrillic ids do not collapse to the generic `call` token.

## AI

- Design the evaluation prompt.
- Define JSON schema for model output.
- Add validation and retry rules for malformed model output.
