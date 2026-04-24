# E2E Manual Validation

This runbook locks the repeatable manual validation path for the current CallEval AI MVP. It covers:

- text transcript submission through the local UI and direct API;
- sidecar transcript submission through `/evaluate-audio`;
- real Vosk ASR through `/evaluate-audio` when a local model and audio file are available.

Run all commands from the repository root:

```powershell
Set-Location C:\CallEval_AI
$env:PYTHONPATH = "src"
```

## 1. Automated Baseline

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Expected success signal:

- pytest exits with code `0`;
- all tests pass;
- no traceback or encoding error appears.

## 2. Run Local UI

Start the dependency-light WSGI UI:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m calleval_ai.ui
```

Open:

```text
http://127.0.0.1:8080/
```

Expected success signal:

- the page opens locally;
- transcript and audio-path submission forms are visible;
- submitting a valid payload renders an evaluation result with anonymized transcript, detected entities, score summary, and manager report.

Stop the UI with `Ctrl+C` in the terminal that runs the server.

## 3. Text Transcript Through UI

In the UI transcript form, use:

```text
ID звонка: manual-ui-text-check

operator: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?
client: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.
operator: Подскажите, пожалуйста, когда вам удобно получить доставку?
client: Желательно завтра утром.
operator: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.
```

Expected success signal:

- the result page contains `manual-ui-text-check`;
- the phone number is replaced with `[PHONE]`;
- at least one detected entity is shown;
- a manager report is rendered.

## 4. Text Transcript Through API

Start the API WSGI app on a separate local port:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -c "from wsgiref.simple_server import make_server; from calleval_ai.api import app; print('CallEval AI API: http://127.0.0.1:8081/'); make_server('127.0.0.1', 8081, app).serve_forever()"
```

In another terminal, call the endpoint directly:

```powershell
$payload = @{
  call_id = "manual-api-text-check"
  language = "ru"
  source = "manual-validation"
  transcript_text = @"
operator: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?
client: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.
operator: Подскажите, пожалуйста, когда вам удобно получить доставку?
client: Желательно завтра утром.
operator: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.
"@
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8081/evaluate-text" `
  -ContentType "application/json; charset=utf-8" `
  -Body $payload
```

Expected success signal:

- response contains `call_id = manual-api-text-check`;
- `anonymized_transcript.text` contains `[PHONE]`;
- `detected_entities` is not empty;
- `evaluation_result.criterion_results` is not empty;
- `rendered_manager_report` is not empty.

## 5. Sidecar Transcript Through `/evaluate-audio`

Sidecar mode does not decode the audio. It validates the local audio path and reads a UTF-8 transcript next to it using the same stem and `.transcript.txt` suffix.

Example checked paths:

```text
C:\CallEval_AI\data\manual_api_audio_check\sample-call.wav
C:\CallEval_AI\data\manual_api_audio_check\sample-call.transcript.txt
```

Keep the API server from section 4 running and call:

```powershell
$payload = @{
  audio_path = "C:\CallEval_AI\data\manual_api_audio_check\sample-call.wav"
  language = "ru"
  call_id = "manual-sidecar-check"
  transcription_provider = "sidecar"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8081/evaluate-audio" `
  -ContentType "application/json; charset=utf-8" `
  -Body $payload
```

Expected success signal:

- response contains `call_id = manual-sidecar-check`;
- `anonymized_transcript.text` contains sidecar text;
- phone PII is masked as `[PHONE]`;
- detected entities are returned;
- evaluation and manager report fields are populated.

Equivalent in-process check, useful when the server is not running:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -c "from calleval_ai.api import evaluate_audio_payload; p={'audio_path': r'C:\CallEval_AI\data\manual_api_audio_check\sample-call.wav','language':'ru','call_id':'manual-sidecar-check','transcription_provider':'sidecar'}; r=evaluate_audio_payload(p); print(r['call_id'], len(r['detected_entities']), r['evaluation_result']['total_score'], bool(r['rendered_manager_report']))"
```

## 6. Real Vosk ASR Through `/evaluate-audio`

Real ASR mode requires:

- the optional `vosk` Python package installed in `.venv`;
- `ffmpeg` available on `PATH`;
- a local Vosk model directory;
- a local audio file that is safe to process and must not contain sensitive private content unless the operator is authorized to use it locally.

Example checked paths:

```text
Audio: C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav
Reference text: C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.txt
Model: C:\CallEval_AI\data\vosk-model-small-ru-0.22
Provider: vosk
```

Dependency checks:

```powershell
.venv\Scripts\python.exe -c "import vosk; print('vosk installed')"
ffmpeg -version
```

Keep the API server from section 4 running and call:

```powershell
$payload = @{
  audio_path = "C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav"
  language = "ru"
  call_id = "manual-real-asr-check"
  transcription_provider = "vosk"
  transcription_model_path = "C:\CallEval_AI\data\vosk-model-small-ru-0.22"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8081/evaluate-audio" `
  -ContentType "application/json; charset=utf-8" `
  -Body $payload
```

Expected success signal:

- response contains `call_id = manual-real-asr-check`;
- `anonymized_transcript.text` is not empty;
- `evaluation_result.criterion_results` is populated;
- `report_summary` is populated;
- `rendered_manager_report` is not empty.

Equivalent in-process check:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -c "from calleval_ai.api import evaluate_audio_payload; p={'audio_path': r'C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav','language':'ru','call_id':'manual-real-asr-check','transcription_provider':'vosk','transcription_model_path': r'C:\CallEval_AI\data\vosk-model-small-ru-0.22'}; r=evaluate_audio_payload(p); print(r['call_id']); print(r['anonymized_transcript']['text']); print(len(r['detected_entities']), r['evaluation_result']['total_score'], bool(r['rendered_manager_report']))"
```

## 7. Mandatory Real-Audio Check Log

Fill this section for every manual real-audio run:

```text
Date:
Operator:
Audio file path:
Provider used:
Vosk model path used:
Vosk package available: yes/no
ffmpeg available: yes/no
Observed transcript:
Transcript quality notes:
Reached anonymization: yes/no
Reached evaluation: yes/no
Reached manager report rendering: yes/no
Blocker, if any:
Follow-up needed:
```

Current local check on 2026-04-22:

```text
Audio file path: C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav
Provider used: vosk
Vosk model path used: C:\CallEval_AI\data\vosk-model-small-ru-0.22
Observed transcript:
unknown: связи составляется киевский сожгите его
unknown: кушать вы сопли там
Transcript quality notes: ASR produced non-empty Russian text, but quality is weak and does not reliably match the reference text. This is enough to validate pipeline reachability, not business-quality transcription.
Reached anonymization: yes
Reached evaluation: yes
Reached manager report rendering: yes
Blocker, if any: none for reachability; ASR quality remains an open risk.
```

## 8. Data Handling Rules

- Do not commit private or sensitive audio files.
- Do not add real customer call recordings to Git.
- Use sidecar transcripts for deterministic checks.
- Use only authorized local audio for real ASR validation.
- Keep Russian text as normal UTF-8 Cyrillic in new docs, fixtures, and tests.
