# Anonymization MVP

CallEval AI masks PII before downstream analysis.

Current public API:

- `anonymize_text(text)` returns anonymized text and detected `PiiEntity` records.
- `anonymize_transcript(transcript)` preserves transcript structure and masks each turn independently.

By default, both functions use the deterministic MVP backend.

Deterministic MVP coverage:

- phone numbers in common Russian formats beginning with `+7` or `8`;
- email addresses;
- order or ticket identifiers when they follow explicit order/request context;
- address fragments when they follow explicit delivery/address context;
- person names only in conservative self-identification phrases such as `меня зовут ...`.

## OpenAI Privacy Filter backend

CallEval AI can also use OpenAI Privacy Filter as an optional backend:

```powershell
git clone https://github.com/openai/privacy-filter C:\CallEval_AI\.external\privacy-filter
.venv\Scripts\python.exe -m pip install -e C:\CallEval_AI\.external\privacy-filter
```

Enable it for one process:

```powershell
$env:CALLEVAL_ANONYMIZATION_BACKEND = "opf"
$env:CALLEVAL_OPF_DEVICE = "cpu"
```

Optional checkpoint pinning:

```powershell
$env:OPF_CHECKPOINT = "C:\path\to\privacy_filter_checkpoint"
```

For the default Hugging Face download, point `OPF_CHECKPOINT` to the `original`
directory, for example `C:\Users\shive\.opf\privacy_filter\original`. If
`OPF_CHECKPOINT` is not set, OPF follows its own default behavior and may use
`~/.opf/privacy_filter/original` or download the checkpoint.

The current local experiment checkpoint is documented in
`docs/privacy_filter_checkpoint.md`. Keep the checkpoint outside the repository
and reuse it for OPF experiments.

OPF labels are mapped into the existing CallEval AI entity schema:

- `private_person` -> `[NAME]`
- `private_phone` -> `[PHONE]`
- `private_email` -> `[EMAIL]`
- `private_address` -> `[ADDRESS]`
- `account_number` -> `[ORDER_NUMBER]`
- `private_url`, `private_date`, `secret`, and unknown labels -> `[PII]`

Non-goals for this MVP:

- free-form NER;
- aggressive masking that removes business meaning from the transcript.
