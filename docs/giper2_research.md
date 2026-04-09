# Giper2 Research Notes

## Source Projects

The shortcuts in the CallEval AI folder point to old `Documents` paths, but the actual projects are in OneDrive:

- `C:\Users\shive\OneDrive\Документы\Secretary_with_anonymization\Giper2`
- `C:\Users\shive\OneDrive\Документы\ООО «Гипер» Нейроанализ звонков с контекстным поиском и многоуровневым контролем качества продаж`

## Main Conclusion

CallEval AI should be treated as a cleaner and more advanced successor to Giper2. The closest match is not the scattered student folders at the top level, but the integrated implementation:

`Giper2\students\shamaraev_dmitry\giper`

That implementation already contains the core product shape:

- FastAPI backend;
- Streamlit dashboard;
- Docker CPU/GPU setup;
- transcription module;
- anonymization module;
- emotion analysis;
- script/checklist checking;
- semantic search with FAISS;
- database layer;
- call processing pipeline;
- LLM provider abstraction;
- tests.

## Giper2 Functional Map

Top-level Giper2 modules are organized by work direction:

1. `01_transcribe`
   Speech-to-text experiments and apps. Includes WhisperX, faster-whisper, GigaAM/NeMo/T-one experiments, stereo channel handling, audio utility code, and WER/comparison ideas.

2. `02_anon`
   Anonymization experiments. Includes LLM anonymization, spaCy/Faker-style masking, synthetic PII examples for names, phones, addresses, passport data, birth dates, locations, and email.

3. `03_scriptcheck`
   Script and checklist compliance checking.

4. `04_semsearch`
   Semantic/contextual search experiments. Includes FAISS-style retrieval and MCP/dialog search experiments.

5. `05_emotion`
   Emotion analysis experiments for text/audio.

6. `06_analytics`
   Placeholder for analytics.

7. `07_webui`
   Interface experiments, including a more complete app interface and emotion analyzer service docs.

8. `08_winbuild`
   Placeholder for Windows build/distribution.

9. `students`
   Mixed implementations. The most useful integrated version is `students\shamaraev_dmitry\giper`.

## Integrated Giper Architecture

The integrated `giper` backend has this logical pipeline:

1. Validate audio file.
2. Detect mono/stereo.
3. Split stereo into manager/client channels when possible.
4. Transcribe speech to text.
5. Anonymize transcript.
6. Analyze emotions for client and manager.
7. Check script/checklist compliance.
8. Add/search transcript in FAISS semantic index.
9. Optionally run LLM analysis on anonymized text.
10. Build summary and save JSON result.
11. Save call/analysis data in SQLite through SQLAlchemy.

API shape from Giper:

- `POST /calls/process`
- `POST /calls/transcribe`
- `POST /calls/anonymize`
- `POST /calls/emotion`
- `POST /calls/check-script`
- `POST /calls/search`
- `GET /calls`
- `GET /health`

## Data Model Ideas To Keep

Giper's database model contains useful entities:

- `Call` - call metadata and links to derived data;
- `CallType` - type-specific analysis and checklist templates;
- `TranscriptionVersion` - ASR model/version outputs and WER/CER metrics;
- `GoldTranscription` - manual reference transcription;
- `AnonymizedText` - masked text and masked entity metadata;
- `ChecklistItem` - item-level compliance evidence;
- `Analysis` - emotion, intent, keywords, speech rate, interruptions, compliance score;
- `QualityScore` - final score, violations, recommendations;
- `Embedding` - semantic search chunks.

For CallEval AI this should be refined into a stricter schema with typed Pydantic models first, then database persistence.

## Product Materials From The Second Project

The second project contains product-level materials, not mainly code:

- dashboard screenshots;
- recommendations for call-center managers;
- customer/demo calls;
- presentation and prototype archives;
- a project context file for a text-dialog analysis system.

The manager recommendation document adds business rules that should become evaluation criteria:

- operator speech speed must be clear and balanced;
- no self-talk or side comments while the client is on hold;
- headset and acoustic leakage matter because client voice can be captured as operator speech;
- phone numbers should be spoken fully, not partially;
- closing phrase should be standardized;
- client name should be used only by template and not repeated excessively;
- addresses, order numbers, equipment brand/model should be spoken by stable templates.

These are important because they affect transcription quality, anonymization quality, 152-FZ compliance, and final evaluation metrics.

## What CallEval AI Should Improve

CallEval AI should not copy Giper2 as-is. It should keep the product direction and rebuild the core more cleanly.

Main improvements:

1. Stricter architecture
   Separate domain logic, adapters, API, storage, AI prompts, and UI. Avoid large files that mix pipeline, I/O, and business rules.

2. Text-first MVP
   Start with transcript evaluation before heavy audio/ML dependencies. This lets us stabilize checklist schemas, scoring, reports, and tests quickly.

3. Evidence-based scoring
   Each score must include evidence quotes, missing elements, confidence, and N/A support. No score without explanation.

4. Model-independent evaluation schema
   The output should be validated JSON/Pydantic, not free text from an LLM.

5. Stronger anonymization contract
   Define entity types, replacement tokens, offset tracking where possible, and checks that raw PII does not reach external LLM evaluation.

6. Multi-level quality model
   Separate technical call quality, operator script compliance, sales quality, client sentiment, risk flags, and manager recommendations.

7. Better test strategy
   Use small anonymized transcript fixtures, golden expected JSON, and unit tests for scoring/anonymization/report generation.

8. Better Node decomposition
   Each Node should own one module: transcript schema, evaluation rubric, anonymization, report generation, API, UI, persistence, search, or audio ingestion.

## Recommended CallEval AI Node Tracks

1. `node/domain-schema`
   Define core Pydantic models: transcript, turn, speaker, checklist item, evidence, evaluation result, report.

2. `node/evaluation-rubric`
   Build the first deterministic/LLM-ready evaluation rubric for call quality and sales compliance.

3. `node/anonymization`
   Implement safe text anonymization for phone, name, address, email, order number, brand/model where needed.

4. `node/report-generation`
   Convert evaluation result into manager-facing summary and operator coaching recommendations.

5. `node/api`
   Add FastAPI endpoints after the text-first pipeline is stable.

6. `node/ui-dashboard`
   Build dashboard only after schema and reports are stable. Use the old dashboard screenshots as target UX references.

7. `node/audio-ingestion`
   Add transcription/audio pipeline later. Reuse Giper2 ideas: stereo split, ASR versioning, WER/CER metrics, gold transcripts.

8. `node/semantic-search`
   Add FAISS/RAG after transcripts and evaluations have stable storage.

## First Master Decision

Start CallEval AI with a text-first core:

`transcript text -> anonymization -> structured evaluation -> report JSON/Markdown`

Audio transcription, dashboard, database, and semantic search should come after the evaluation contract is stable.
