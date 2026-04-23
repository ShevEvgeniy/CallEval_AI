# OpenAI Privacy Filter Checkpoint

This project can reuse a local OpenAI Privacy Filter checkpoint for anonymization
experiments.

Local checkpoint path:

```text
C:\Users\shive\.opf\privacy_filter\original
```

This directory contains the Hugging Face `openai/privacy-filter` `original`
checkpoint files, including the large `model.safetensors` file. Keep this
checkpoint outside `C:\CallEval_AI` so the repository stays small and the same
local model can be reused by other experiments.

Use it with the optional OPF anonymization backend:

```powershell
$env:CALLEVAL_ANONYMIZATION_BACKEND = "opf"
$env:CALLEVAL_OPF_DEVICE = "cpu"
$env:OPF_CHECKPOINT = "C:\Users\shive\.opf\privacy_filter\original"
```

The default project behavior remains the deterministic anonymization backend.
Enable OPF only for experiments unless a task explicitly asks to evaluate or
promote the OPF path.

Current experiment status:

- OpenAI Privacy Filter is integrated as an optional backend in
  `src/calleval_ai/anonymization.py`.
- A repeatable side-by-side evaluation command exists in
  `src/calleval_ai/anonymization_eval.py` for approved text-only samples.
- The local checkpoint has been downloaded and a basic CPU redaction smoke test
  has passed.
- The model may mask wider spans than the deterministic backend, so quality
  should be reviewed on approved transcripts before making OPF the default.
