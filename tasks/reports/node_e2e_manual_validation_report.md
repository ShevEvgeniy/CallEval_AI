# Node Report: e2e-manual-validation

## Changed Files

- `docs/e2e_manual_validation.md`
- `tasks/reports/node_e2e_manual_validation_report.md`

## Implemented Work

- Added a concise operator-facing E2E manual validation runbook.
- Documented local UI startup and manual UI checks for text transcript and audio-path submission.
- Documented direct API calls for `/evaluate-text` and `/evaluate-audio`.
- Included deterministic sidecar transcript validation through `/evaluate-audio`.
- Included real Vosk ASR validation through `/evaluate-audio`, with dependency checks, model path, audio path, provider, expected success signals, and a required real-audio check log.
- Preserved the current MVP architecture; no API, UI, transcription, anonymization, evaluation, or reporting code was changed.

## Verification Commands and Results

Command:

```powershell
.venv\Scripts\python.exe -c "import vosk; print('vosk installed')"
```

Result:

```text
vosk installed
```

Command:

```powershell
ffmpeg -version
```

Result:

```text
ffmpeg version 7.1.1-essentials_build-www.gyan.dev
```

Command:

```powershell
$job = Start-Job -ScriptBlock {
  Set-Location 'C:\CallEval_AI'
  $env:PYTHONPATH = 'src'
  .\.venv\Scripts\python.exe -c "from wsgiref.simple_server import make_server; from calleval_ai.api import app; make_server('127.0.0.1', 8081, app).serve_forever()"
}
Start-Sleep -Seconds 2
$payload = @{
  call_id = 'manual-api-text-check'
  language = 'ru'
  source = 'manual-validation'
  transcript_text = @"
operator: Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?
client: Меня зовут Иван Петров, мой номер +7 999 123-45-67. Хочу уточнить сроки поставки.
operator: Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.
"@
} | ConvertTo-Json
$r = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8081/evaluate-text' -ContentType 'application/json; charset=utf-8' -Body $payload
"call_id=$($r.call_id) entities=$($r.detected_entities.Count) report=$([bool]$r.rendered_manager_report) phone_masked=$($r.anonymized_transcript.text.Contains('[PHONE]'))"
Stop-Job $job
Remove-Job $job -Force
```

Result:

```text
call_id=manual-api-text-check entities=2 report=True phone_masked=True
```

Command:

```powershell
$env:PYTHONPATH='src'; .venv\Scripts\python.exe -c "from calleval_ai.api import evaluate_audio_payload; p={'audio_path': r'C:\CallEval_AI\data\manual_api_audio_check\sample-call.wav','language':'ru','call_id':'manual-sidecar-check','transcription_provider':'sidecar'}; r=evaluate_audio_payload(p); print('call_id=', r['call_id']); print('entities=', len(r['detected_entities'])); print('score=', r['evaluation_result']['total_score'], '/', r['evaluation_result']['max_score']); print('report=', bool(r['rendered_manager_report'])); print('phone_masked=', '[PHONE]' in r['anonymized_transcript']['text'])"
```

Result:

```text
call_id= manual-sidecar-check
entities= 1
score= 52.5 / 100
report= True
phone_masked= True
```

Command:

```powershell
$env:PYTHONPATH='src'; .venv\Scripts\python.exe -c "from calleval_ai.api import evaluate_audio_payload; p={'audio_path': r'C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav','language':'ru','call_id':'manual-real-asr-check','transcription_provider':'vosk','transcription_model_path': r'C:\CallEval_AI\data\vosk-model-small-ru-0.22'}; r=evaluate_audio_payload(p); print('call_id=', r['call_id']); print('transcript=', r['anonymized_transcript']['text']); print('entities=', len(r['detected_entities'])); print('score=', r['evaluation_result']['total_score'], '/', r['evaluation_result']['max_score']); print('report=', bool(r['rendered_manager_report']))"
```

Result:

```text
call_id= manual-real-asr-check
transcript= unknown: связи составляется киевский сожгите его
unknown: кушать вы сопли там
entities= 0
score= 5.0 / 100
report= True
```

Full regression command:

```powershell
.venv\Scripts\python.exe -m pytest tests
```

Result:

```text
81 passed in 0.19s
```

## Manual Real-Audio Check Result

- Audio file path used: `C:\CallEval_AI\data\manual_real_asr_check\0004_001_telephone-5.wav`
- Provider used: `vosk`
- Vosk model path used: `C:\CallEval_AI\data\vosk-model-small-ru-0.22`
- Vosk package available: yes
- ffmpeg available: yes
- Observed transcript:

```text
unknown: связи составляется киевский сожгите его
unknown: кушать вы сопли там
```

- Transcript quality notes: ASR produced non-empty Russian text, but quality is weak and does not reliably match the reference text. This validates pipeline reachability, not final ASR quality.
- Reached anonymization: yes
- Reached evaluation: yes
- Reached manager report rendering: yes
- Blocker: none for reachability. ASR quality remains open.

## Risks / Open Questions

- The current local Vosk sample reaches the full pipeline, but recognition quality is weak on the checked audio sample.
- Real business validation still needs an authorized representative audio sample with known expected content.
- Existing source and test files contain older mojibake Russian strings that were not modified in this node. New runbook and report text use normal UTF-8 Cyrillic.

## Recommended Next Node

Recommended next node: `node/asr-quality-sample-set`.

Goal: add a small approved, non-sensitive real-audio sample set and expected transcript-quality notes so real ASR validation can distinguish pipeline reachability from acceptable recognition quality.
