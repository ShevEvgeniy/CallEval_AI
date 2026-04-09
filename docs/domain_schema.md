# Domain Schema

CallEval AI now has a strict text-first domain schema in `src/calleval_ai/domain.py`.

The current model set covers:

- transcript input with speaker roles and turn timing;
- anonymization entities with placeholders and optional offsets;
- evaluation criteria, evidence quotes, and criterion-level results;
- aggregate call evaluation with computed total score and percentage;
- manager-facing report summary.

The schema uses frozen standard-library dataclasses with validation in `__post_init__` to avoid introducing new dependencies before the project packaging and adapter layers are settled.
