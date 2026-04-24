import json
from pathlib import Path

import pytest

from calleval_ai.asr_quality import (
    AsrQualitySampleMetadata,
    character_error_rate,
    compare_transcripts,
    load_sample_metadata,
    normalize_transcript_text,
    word_error_rate,
)


def test_normalize_transcript_text_preserves_russian_words() -> None:
    assert (
        normalize_transcript_text("  Здравствуйте, Ёлка!\nНужна поставка: завтра.  ")
        == "здравствуйте елка нужна поставка завтра"
    )


def test_character_error_rate_for_synthetic_russian_text() -> None:
    expected = "клиент просит доставку завтра"
    recognized = "клиент просит поставку завтра"

    assert character_error_rate(expected, recognized) == pytest.approx(1 / 29)


def test_word_error_rate_for_synthetic_russian_text() -> None:
    expected = "клиент просит доставку завтра"
    recognized = "клиент просит поставку завтра"

    assert word_error_rate(expected, recognized) == pytest.approx(1 / 4)


def test_error_rates_are_zero_for_case_and_punctuation_only_changes() -> None:
    expected = "Оператор: Добрый день, компания Гипер."
    recognized = "оператор добрый день компания гипер"

    assert character_error_rate(expected, recognized) == 0.0
    assert word_error_rate(expected, recognized) == 0.0


def test_compare_transcripts_exposes_sanity_checks() -> None:
    metrics = compare_transcripts(
        "добрый день компания гипер",
        "ну добрый день компания гипер подскажите вопрос",
    )

    assert metrics.exact_match is False
    assert metrics.expected_in_recognized is True
    assert metrics.recognized_in_expected is False
    assert metrics.word_error_rate == pytest.approx(3 / 4)


def test_empty_expected_text_handles_empty_and_non_empty_recognition() -> None:
    assert character_error_rate("", "") == 0.0
    assert word_error_rate("", "") == 0.0
    assert character_error_rate("", "текст") == 1.0
    assert word_error_rate("", "текст") == 1.0


def test_load_sample_metadata_validates_manifest_contract(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "samples": [
                    {
                        "sample_id": "ru-demo-001",
                        "audio_path": "audio/ru-demo-001.wav",
                        "expected_transcript_path": "expected/ru-demo-001.txt",
                        "language": "ru",
                        "provider": "vosk",
                        "model_path": "C:/models/vosk-model-small-ru",
                        "consent_safety_note": "Синтетический тестовый диалог без ПДн.",
                        "quality_notes": "Чистая дикторская речь.",
                        "sample_file_committed": False,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    samples = load_sample_metadata(manifest_path)

    assert samples == (
        AsrQualitySampleMetadata(
            sample_id="ru-demo-001",
            audio_path="audio/ru-demo-001.wav",
            expected_transcript_path="expected/ru-demo-001.txt",
            language="ru",
            provider="vosk",
            model_path="C:/models/vosk-model-small-ru",
            consent_safety_note="Синтетический тестовый диалог без ПДн.",
            quality_notes="Чистая дикторская речь.",
            sample_file_committed=False,
        ),
    )


def test_load_sample_metadata_rejects_missing_required_fields(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "samples": [
                    {
                        "sample_id": "ru-demo-001",
                        "audio_path": "audio/ru-demo-001.wav",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="expected_transcript_path"):
        load_sample_metadata(manifest_path)


def test_load_sample_metadata_rejects_duplicate_sample_id(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    sample = {
        "sample_id": "ru-demo-001",
        "audio_path": "audio/ru-demo-001.wav",
        "expected_transcript_path": "expected/ru-demo-001.txt",
        "language": "ru",
        "provider": "vosk",
        "model_path": None,
        "consent_safety_note": "Синтетический тестовый диалог без ПДн.",
        "quality_notes": "Чистая дикторская речь.",
        "sample_file_committed": False,
    }
    manifest_path.write_text(
        json.dumps(
            {
                "samples": [
                    sample,
                    {
                        **sample,
                        "audio_path": "audio/ru-demo-001-copy.wav",
                        "expected_transcript_path": "expected/ru-demo-001-copy.txt",
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate sample_id: ru-demo-001"):
        load_sample_metadata(manifest_path)
