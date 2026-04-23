from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from calleval_ai.domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    OverallStatus,
    ReportSummary,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)
from calleval_ai.result_history import (
    build_result_export_paths,
    export_result_bundle,
    normalize_call_id_for_path,
)


def _build_transcript(*, call_id: str, operator_text: str, client_text: str) -> Transcript:
    return Transcript(
        call_id=call_id,
        language="ru",
        source="test",
        turns=(
            TranscriptTurn(speaker=SpeakerRole.OPERATOR, text=operator_text),
            TranscriptTurn(speaker=SpeakerRole.CLIENT, text=client_text),
        ),
    )


def _build_evaluation(call_id: str) -> CallEvaluationResult:
    return CallEvaluationResult(
        call_id=call_id,
        criterion_results=(
            CriterionResult(
                criterion_id="greeting_identification",
                score=10,
                max_score=10,
                status=CriterionStatus.PASSED,
                comment="Сильное начало разговора.",
            ),
        ),
        recommendations=("Сохранить текущую структуру приветствия.",),
    )


def _build_summary(call_id: str) -> ReportSummary:
    return ReportSummary(
        call_id=call_id,
        overall_status=OverallStatus.EXCELLENT,
        short_summary="Качество звонка высокое.",
        strengths=("Оператор быстро представился.",),
        next_actions=("Продолжать использовать текущий сценарий.",),
    )


def test_normalize_call_id_for_path_replaces_unsafe_characters() -> None:
    assert normalize_call_id_for_path("  call 42 / demo?  ") == "call-42-demo"


def test_build_result_export_paths_uses_deterministic_layout(tmp_path: Path) -> None:
    exported_at = datetime(2026, 4, 23, 19, 5, 7, tzinfo=timezone.utc)

    paths = build_result_export_paths(
        call_id="call 42/demo",
        exported_at=exported_at,
        export_root=tmp_path,
    )

    assert paths.bundle_dir == (
        tmp_path / "2026" / "04" / "23" / "20260423T190507Z_call-42-demo"
    )
    assert paths.manifest_path == paths.bundle_dir / "manifest.json"
    assert paths.anonymized_transcript_path == paths.bundle_dir / "anonymized_transcript.txt"
    assert paths.evaluation_result_path == paths.bundle_dir / "evaluation_result.json"
    assert paths.report_summary_path == paths.bundle_dir / "report_summary.json"
    assert paths.manager_report_path == paths.bundle_dir / "manager_report.md"


def test_export_result_bundle_writes_expected_files(tmp_path: Path) -> None:
    transcript = _build_transcript(
        call_id="call-export-1",
        operator_text="Здравствуйте, меня зовут Анна.",
        client_text="Меня зовут Иван, номер +7 999 123-45-67.",
    )
    anonymized_transcript = _build_transcript(
        call_id="call-export-1",
        operator_text="Здравствуйте, меня зовут [NAME].",
        client_text="Меня зовут [NAME], номер [PHONE].",
    )
    exported_at = datetime(2026, 4, 23, 19, 10, 0, tzinfo=timezone.utc)

    paths = export_result_bundle(
        transcript=transcript,
        anonymized_transcript=anonymized_transcript,
        evaluation_result=_build_evaluation("call-export-1"),
        report_summary=_build_summary("call-export-1"),
        rendered_manager_report="# Отчет\n\nВсе хорошо.",
        export_root=tmp_path,
        exported_at=exported_at,
    )

    manifest = json.loads(paths.manifest_path.read_text(encoding="utf-8"))
    evaluation = json.loads(paths.evaluation_result_path.read_text(encoding="utf-8"))
    summary = json.loads(paths.report_summary_path.read_text(encoding="utf-8"))

    assert paths.bundle_dir.is_dir()
    assert manifest == {
        "artifacts": {
            "anonymized_transcript": "anonymized_transcript.txt",
            "evaluation_result": "evaluation_result.json",
            "manager_report": "manager_report.md",
            "report_summary": "report_summary.json",
        },
        "call_id": "call-export-1",
        "exported_at": "2026-04-23T19:10:00Z",
        "language": "ru",
    }
    assert (
        paths.anonymized_transcript_path.read_text(encoding="utf-8")
        == "operator: Здравствуйте, меня зовут [NAME].\nclient: Меня зовут [NAME], номер [PHONE]."
    )
    assert evaluation["call_id"] == "call-export-1"
    assert evaluation["criterion_results"][0]["comment"] == "Сильное начало разговора."
    assert summary["overall_status"] == "excellent"
    assert paths.manager_report_path.read_text(encoding="utf-8") == "# Отчет\n\nВсе хорошо."


def test_export_result_bundle_rejects_existing_bundle_without_overwrite(tmp_path: Path) -> None:
    transcript = _build_transcript(
        call_id="call-overwrite",
        operator_text="Здравствуйте.",
        client_text="Хочу уточнить сроки.",
    )
    exported_at = datetime(2026, 4, 23, 19, 20, 0, tzinfo=timezone.utc)

    export_result_bundle(
        transcript=transcript,
        anonymized_transcript=transcript,
        evaluation_result=_build_evaluation("call-overwrite"),
        report_summary=_build_summary("call-overwrite"),
        rendered_manager_report="initial report",
        export_root=tmp_path,
        exported_at=exported_at,
    )

    with pytest.raises(FileExistsError):
        export_result_bundle(
            transcript=transcript,
            anonymized_transcript=transcript,
            evaluation_result=_build_evaluation("call-overwrite"),
            report_summary=_build_summary("call-overwrite"),
            rendered_manager_report="replacement report",
            export_root=tmp_path,
            exported_at=exported_at,
        )


def test_export_result_bundle_overwrites_existing_files_when_requested(tmp_path: Path) -> None:
    transcript = _build_transcript(
        call_id="call-overwrite-ok",
        operator_text="Здравствуйте.",
        client_text="Хочу уточнить сроки.",
    )
    exported_at = datetime(2026, 4, 23, 19, 25, 0, tzinfo=timezone.utc)

    export_result_bundle(
        transcript=transcript,
        anonymized_transcript=transcript,
        evaluation_result=_build_evaluation("call-overwrite-ok"),
        report_summary=_build_summary("call-overwrite-ok"),
        rendered_manager_report="first version",
        export_root=tmp_path,
        exported_at=exported_at,
    )

    paths = export_result_bundle(
        transcript=transcript,
        anonymized_transcript=transcript,
        evaluation_result=_build_evaluation("call-overwrite-ok"),
        report_summary=_build_summary("call-overwrite-ok"),
        rendered_manager_report="second version",
        export_root=tmp_path,
        exported_at=exported_at,
        overwrite=True,
    )

    assert paths.manager_report_path.read_text(encoding="utf-8") == "second version"


def test_export_result_bundle_preserves_utf8_russian_text(tmp_path: Path) -> None:
    transcript = _build_transcript(
        call_id="звонок-экспорт",
        operator_text="Здравствуйте, меня зовут Анна.",
        client_text="Нужна доставка в Казань.",
    )
    anonymized_transcript = _build_transcript(
        call_id="звонок-экспорт",
        operator_text="Здравствуйте, меня зовут [NAME].",
        client_text="Нужна доставка в [LOCATION].",
    )
    exported_at = datetime(2026, 4, 23, 19, 30, 0, tzinfo=timezone.utc)

    paths = export_result_bundle(
        transcript=transcript,
        anonymized_transcript=anonymized_transcript,
        evaluation_result=_build_evaluation("звонок-экспорт"),
        report_summary=ReportSummary(
            call_id="звонок-экспорт",
            overall_status=OverallStatus.SATISFACTORY,
            short_summary="Данные сохранены без искажений.",
            strengths=("Корректная локализация.",),
            weaknesses=("Нужна более точная детализация условий.",),
            next_actions=("Проверить повторный экспорт.",),
        ),
        rendered_manager_report="# Отчет\n\nКлиент из Казани, текст читается корректно.",
        export_root=tmp_path,
        exported_at=exported_at,
    )

    assert "Казани" in paths.manager_report_path.read_text(encoding="utf-8")
    assert "искажений" in paths.report_summary_path.read_text(encoding="utf-8")
    assert "Нужна доставка в [LOCATION]." in paths.anonymized_transcript_path.read_text(
        encoding="utf-8"
    )
