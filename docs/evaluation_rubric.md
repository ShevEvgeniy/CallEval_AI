# Evaluation Rubric

CallEval AI now includes a first reusable rubric catalog in `src/calleval_ai/rubric.py`.

The default rubric is designed for the text-first MVP and covers:

- greeting and identification;
- need discovery;
- clarity of explanation;
- politeness and tone;
- objection handling;
- next steps and closing;
- script and checklist compliance;
- PII and compliance-safe phrasing.

Each rubric entry reuses the domain `EvaluationCriterion` model and adds lightweight scoring guidance:

- stable criterion id;
- title and description;
- max score and critical flag;
- deterministic notes for full, partial, and zero score;
- optional notes for not-applicable handling and evaluator reminders.

The catalog is intentionally simple. It is meant to support later deterministic evaluators and LLM-backed evaluators without defining the evaluation engine yet.
