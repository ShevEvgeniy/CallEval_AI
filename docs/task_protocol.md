# Task Protocol

## Roles

Master:

- owns project direction and architecture;
- writes clear Node tasks;
- reviews implementation and tests;
- updates roadmap and decisions.

Node:

- solves one narrow task;
- reads relevant project files before editing;
- avoids unrelated refactors;
- reports changed files, verification steps, and risks.

## Node Task Format

Each Node task should include:

- Node name;
- goal;
- boundaries;
- expected output;
- files or modules likely involved;
- verification command or manual check;
- reporting format.

## Master <-> Node Handoff

Current handoff between Master and Node is file-first and chat-assisted:

- Master prepares the task in `tasks/` and, when needed, reuses prompt templates from `prompts/`;
- the task is passed into a separate Codex Desktop Node chat;
- Node reads the repository files directly from the shared workspace;
- Node reports back in a fixed text format so Master can review scope, verification, and risks.

Default handoff should be file-based, not prompt copy/paste. To reduce ambiguity, project state should live in repository files rather than only in chat history.

Recommended Node launch message:

- `Read C:\CallEval_AI\tasks\node_<task_name>.md and execute the task fully as written. Return the result in the specified format.`

Copy/paste of the full prompt is now a fallback, not the default.

Recommended artifacts:

- task prompt in `tasks/node_*.md`;
- Node result report in `tasks/reports/node_<task_name>_report.md`;
- Master status updates in `tasks/active.md` and `tasks/done.md`.

## Node Report Standard

Node should return results in chat and also write the same result into a repository report file when practical.

Recommended report path:

- `tasks/reports/node_<task_name>_report.md`

Recommended report contents:

- Node name;
- branch name when git-backed work is used;
- changed files;
- implemented behavior;
- verification;
- risks or open questions;
- recommended next Node.

This gives Master a stable artifact to review directly from the workspace without depending on chat history alone.

## Git Rule

Git is the isolation and integration layer for Node work.

Default rule:

- one Node task = one branch;
- Node does not work directly in the main integration branch;
- Master reviews the diff before accepting the result.

Recommended branch naming:

- `codex/node-domain-schema`
- `codex/node-evaluation-rubric`
- `codex/node-anonymization`

Expected Node report fields for git-backed work:

- branch name;
- changed files;
- verification;
- risks or open questions.

Integration flow:

1. Master defines the task.
2. A task branch is created.
3. Node implements only that task in its branch.
4. Node reports results.
5. Master reviews the diff and either accepts, requests changes, or rejects.
6. Only accepted work is merged into the main integration branch.

## Integration Rule

No Node result should be integrated until Master checks:

- scope matches the task;
- no unrelated files were changed;
- tests or manual verification are described;
- sensitive data was not added;
- documentation was updated when behavior changed.
