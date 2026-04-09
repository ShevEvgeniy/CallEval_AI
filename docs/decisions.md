# Decisions

This file records architectural and workflow decisions.

## 2026-04-08: Use Master/Node Workflow

Decision: organize development with one Master control loop and separate Node task loops.

Reason: the project will likely involve separate concerns such as transcript processing, evaluation, anonymization, reports, and UI. Narrow Node tasks reduce accidental changes and make review easier.

## 2026-04-08: Use Git Task Branches For Node Integration

Decision: each Node task should be implemented in its own Git branch and reviewed by Master before merge into the main integration branch.

Reason: task branches isolate narrow changes, reduce overlap between Node tasks, and make acceptance or rollback straightforward during Master review.

## 2026-04-08: Use File-Based Handoff And Node Reports

Decision: Master-to-Node handoff should default to task files in `tasks/`, and Node-to-Master return should be recorded in `tasks/reports/` in addition to chat when practical.

Reason: file-based handoff reduces prompt-copy errors, keeps task state inside the repository, and gives Master a stable artifact for review even when chat history is noisy or incomplete.

## 2026-04-08: MVP Transcript Evaluation Is Russian-Only

Decision: the text-first MVP evaluator should treat Russian as the only supported transcript language for now.

Reason: the project's current target call material is Russian, so heuristic evaluation should be built around Russian-language patterns first instead of pretending to support multilingual input with weak English-only rules.
