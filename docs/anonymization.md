# Anonymization MVP

CallEval AI masks a small deterministic set of Russian PII before downstream analysis.

Current public API:

- `anonymize_text(text)` returns anonymized text and detected `PiiEntity` records.
- `anonymize_transcript(transcript)` preserves transcript structure and masks each turn independently.

Current MVP coverage:

- phone numbers in common Russian formats beginning with `+7` or `8`;
- email addresses;
- order or ticket identifiers when they follow explicit order/request context;
- address fragments when they follow explicit delivery/address context;
- person names only in conservative self-identification phrases such as `меня зовут ...`.

Non-goals for this MVP:

- free-form NER;
- external models;
- aggressive masking that removes business meaning from the transcript.
