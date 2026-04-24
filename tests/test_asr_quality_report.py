import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from calleval_ai.asr_quality_report import (
    build_asr_quality_report,
    main,
    render_text_summary,
    results_to_json,
)


def _write_manifest(tmp_path: Path, *, recognized_path: str = "recognized/ru-demo-001.txt") -> Path:
    (tmp_path / "expected").mkdir()
    (tmp_path / "recognized").mkdir()
    (tmp_path / "expected" / "ru-demo-001.txt").write_text(
        "Клиент просит доставку завтра.",
        encoding="utf-8",
    )
    (tmp_path / "recognized" / "ru-demo-001.txt").write_text(
        "клиент просит поставку завтра",
        encoding="utf-8",
    )
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "samples": [
                    {
                        "sample_id": "ru-demo-001",
                        "audio_path": "audio/ru-demo-001.wav",
                        "expected_transcript_path": "expected/ru-demo-001.txt",
                        "recognized_transcript_path": recognized_path,
                        "language": "ru",
                        "provider": "synthetic-sidecar",
                        "model_path": None,
                        "consent_safety_note": "Синтетический диалог без ПДн.",
                        "quality_notes": "Проверка одной ошибки распознавания.",
                        "sample_file_committed": False,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest_path


def test_build_asr_quality_report_uses_manifest_recognized_path(tmp_path: Path) -> None:
    manifest_path = _write_manifest(tmp_path)

    results = build_asr_quality_report(manifest_path)

    assert len(results) == 1
    result = results[0]
    assert result.sample_id == "ru-demo-001"
    assert result.character_error_rate == pytest.approx(1 / 29)
    assert result.word_error_rate == pytest.approx(1 / 4)
    assert result.exact_match is False
    assert result.error is None


def test_build_asr_quality_report_can_use_recognized_dir_override(tmp_path: Path) -> None:
    manifest_path = _write_manifest(tmp_path, recognized_path="recognized/missing.txt")
    override_dir = tmp_path / "override"
    override_dir.mkdir()
    (override_dir / "ru-demo-001.txt").write_text(
        "Клиент просит доставку завтра.",
        encoding="utf-8",
    )

    results = build_asr_quality_report(manifest_path, recognized_dir=override_dir)

    assert results[0].exact_match is True
    assert results[0].character_error_rate == 0.0
    assert results[0].word_error_rate == 0.0


def test_build_asr_quality_report_reports_missing_recognized_output(tmp_path: Path) -> None:
    manifest_path = _write_manifest(tmp_path, recognized_path="recognized/missing.txt")

    results = build_asr_quality_report(manifest_path)

    assert results[0].character_error_rate is None
    assert results[0].word_error_rate is None
    assert results[0].exact_match is False
    assert "missing recognized transcript" in results[0].error


def test_render_text_summary_includes_required_fields(tmp_path: Path) -> None:
    result = build_asr_quality_report(_write_manifest(tmp_path))[0]

    output = render_text_summary([result])

    assert "sample_id: ru-demo-001" in output
    assert "CER: 0.0345" in output
    assert "WER: 0.2500" in output
    assert "exact_match: no" in output
    assert "notes: Проверка одной ошибки распознавания." in output


def test_results_to_json_preserves_russian_text(tmp_path: Path) -> None:
    result = build_asr_quality_report(_write_manifest(tmp_path))[0]

    payload = json.loads(results_to_json([result]))

    assert payload[0]["notes"] == "Проверка одной ошибки распознавания."


def test_cli_main_returns_nonzero_for_missing_recognized_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    manifest_path = _write_manifest(tmp_path, recognized_path="recognized/missing.txt")

    exit_code = main(["--manifest", str(manifest_path)])

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "missing recognized transcript" in output


def test_cli_module_invocation_prints_json(tmp_path: Path) -> None:
    manifest_path = _write_manifest(tmp_path)
    env = {
        **os.environ,
        "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
        "PYTHONIOENCODING": "utf-8",
    }

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "calleval_ai.asr_quality_report",
            "--manifest",
            str(manifest_path),
            "--json",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )

    payload = json.loads(completed.stdout)
    assert payload[0]["sample_id"] == "ru-demo-001"
    assert payload[0]["word_error_rate"] == pytest.approx(0.25)
