# Local UI

The MVP UI is a dependency-light WSGI app for local operator checks. It is intentionally small and reuses the existing API payload functions.

## Run

From the repository root:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m calleval_ai.ui
```

Open:

```text
http://127.0.0.1:8080/
```

## Supported flows

- `GET /` renders the transcript and audio submission forms.
- `POST /evaluate-text` accepts transcript text in `Speaker: text` format and renders the evaluation result as HTML.
- `POST /evaluate-audio` accepts a local audio path, provider selection (`sidecar` or `vosk`), and optional Vosk model path, then renders the evaluation result as HTML.

For the deterministic sidecar flow, place a UTF-8 transcript next to the audio file using the same stem and `.transcript.txt` suffix:

```text
sample-call.wav
sample-call.transcript.txt
```

The sidecar transcript uses one turn per line:

```text
operator: Здравствуйте, меня зовут Анна.
client: Хочу уточнить сроки поставки.
```

## Output

Successful submissions show:

- anonymized transcript text;
- detected entity metadata;
- score and overall status summary;
- rendered manager report.

API validation errors are shown directly on the page.
