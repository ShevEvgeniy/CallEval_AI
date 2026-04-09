from calleval_ai.domain import (
    CallEvaluationResult,
    CriterionResult,
    CriterionStatus,
    Evidence,
    OverallStatus,
    SpeakerRole,
    Transcript,
    TranscriptTurn,
)
from calleval_ai.reporting import (
    build_report_summary,
    derive_overall_status,
    evaluate_and_render_report,
    render_manager_report,
)
from tests.report_fixtures import REPORT_FIXTURES, get_report_fixture


def _criterion_result(
    criterion_id: str,
    *,
    score: float,
    max_score: float,
    status: CriterionStatus,
    evidence_quote: str | None = None,
    missing_elements: tuple[str, ...] = (),
    comment: str | None = None,
) -> CriterionResult:
    evidence = ()
    if evidence_quote is not None:
        evidence = (
            Evidence(
                turn_index=0,
                quote=evidence_quote,
                speaker=SpeakerRole.OPERATOR,
            ),
        )
    return CriterionResult(
        criterion_id=criterion_id,
        score=score,
        max_score=max_score,
        status=status,
        evidence=evidence,
        missing_elements=missing_elements,
        comment=comment,
    )


def test_strong_evaluation_produces_summary_with_strengths() -> None:
    evaluation = CallEvaluationResult(
        call_id="call-strong",
        criterion_results=(
            _criterion_result(
                "greeting_identification",
                score=10,
                max_score=10,
                status=CriterionStatus.PASSED,
                evidence_quote="Здравствуйте, меня зовут Анна, компания Гипер.",
                comment="Четкое и профессиональное начало разговора.",
            ),
            _criterion_result(
                "need_discovery",
                score=15,
                max_score=15,
                status=CriterionStatus.PASSED,
                evidence_quote="Подскажите, пожалуйста, какие сроки вам подходят?",
                comment="Оператор уточнил запрос до предложения решения.",
            ),
            _criterion_result(
                "next_steps_closing",
                score=10,
                max_score=10,
                status=CriterionStatus.PASSED,
                evidence_quote="Я отправлю расчет сегодня. Спасибо за звонок.",
                comment="Понятный следующий шаг и корректное завершение звонка.",
            ),
        ),
    )

    summary = build_report_summary(evaluation)

    assert summary.overall_status is OverallStatus.EXCELLENT
    assert summary.strengths
    assert any("Приветствие и представление" in item for item in summary.strengths)
    assert "Качество звонка оценено как" in summary.short_summary
    assert not summary.weaknesses


def test_failed_critical_criterion_pushes_status_to_critical() -> None:
    evaluation = CallEvaluationResult(
        call_id="call-critical",
        criterion_results=(
            _criterion_result(
                "greeting_identification",
                score=0,
                max_score=10,
                status=CriterionStatus.FAILED,
                missing_elements=("профессиональное открытие разговора",),
                comment="Разговор начинается без приветствия и представления.",
            ),
            _criterion_result(
                "need_discovery",
                score=7.5,
                max_score=15,
                status=CriterionStatus.PARTIAL,
                missing_elements=("более глубокое уточнение потребности",),
            ),
        ),
        risk_flags=("greeting_identification: failed",),
    )

    assert derive_overall_status(evaluation) is OverallStatus.CRITICAL


def test_rendered_report_contains_required_russian_sections_and_text() -> None:
    evaluation = CallEvaluationResult(
        call_id="call-render",
        criterion_results=(
            _criterion_result(
                "greeting_identification",
                score=10,
                max_score=10,
                status=CriterionStatus.PASSED,
                evidence_quote="Здравствуйте, меня зовут Анна.",
                comment="Профессиональное открытие разговора присутствует.",
            ),
            _criterion_result(
                "next_steps_closing",
                score=0,
                max_score=10,
                status=CriterionStatus.FAILED,
                missing_elements=("четкий следующий шаг", "финальная закрывающая фраза"),
                comment="Разговор завершен резко.",
            ),
        ),
        recommendations=("Добавить четкий следующий шаг и финальную закрывающую фразу.",),
    )

    report = render_manager_report(evaluation)

    assert "call-render" in report
    assert "Итоговый балл: 10/20 (50.0%)" in report
    assert "## Общая сводка" in report
    assert "## Сильные стороны" in report
    assert "## Зоны роста" in report
    assert "## Рекомендованные действия" in report
    assert "Краткий вывод: Качество звонка оценено как" in report
    assert "Усилить критерий" in report
    assert "Приветствие и представление" in report
    assert "Следующие шаги и завершение" in report
    assert "| Приветствие и представление | выполнено | 10/10 |" in report
    assert "| Следующие шаги и завершение | не выполнено | 0/10 |" in report


def test_next_actions_include_recommendations_and_missing_elements() -> None:
    evaluation = CallEvaluationResult(
        call_id="call-actions",
        criterion_results=(
            _criterion_result(
                "script_checklist_compliance",
                score=10,
                max_score=20,
                status=CriterionStatus.PARTIAL,
                missing_elements=("обязательный шаг завершения",),
            ),
        ),
        recommendations=("Проверить финальный блок скрипта.",),
    )

    summary = build_report_summary(evaluation)

    assert "Проверить финальный блок скрипта." in summary.next_actions
    assert any("обязательный шаг завершения" in item for item in summary.next_actions)


def test_evaluate_and_render_report_works_with_normal_russian_cyrillic_transcript() -> None:
    transcript = Transcript(
        call_id="call-from-transcript",
        language="ru",
        turns=(
            TranscriptTurn(
                speaker=SpeakerRole.OPERATOR,
                text="Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?",
            ),
            TranscriptTurn(
                speaker=SpeakerRole.CLIENT,
                text="Мне нужно уточнить сроки доставки.",
            ),
            TranscriptTurn(
                speaker=SpeakerRole.OPERATOR,
                text="Подскажите, пожалуйста, когда вам удобно получить доставку?",
            ),
            TranscriptTurn(
                speaker=SpeakerRole.OPERATOR,
                text="Я отправлю подтверждение сегодня. Спасибо за звонок, до свидания.",
            ),
        ),
    )

    report = evaluate_and_render_report(transcript)

    assert "Отчет по оценке звонка: call-from-transcript" in report
    assert "## Разбор по критериям" in report
    assert "## Рекомендованные действия" in report


def test_fixture_reports_match_golden_outputs_exactly() -> None:
    for fixture in REPORT_FIXTURES:
        report = evaluate_and_render_report(fixture.build_transcript())
        assert report == fixture.read_golden_report()


def test_strong_fixture_report_locks_section_order_and_russian_labels() -> None:
    fixture = get_report_fixture("strong")
    report = evaluate_and_render_report(fixture.build_transcript())

    expected_sections = (
        "## Общая сводка",
        "## Сильные стороны",
        "## Зоны роста",
        "## Рекомендованные действия",
        "## Разбор по критериям",
    )
    section_positions = [report.index(section) for section in expected_sections]

    assert section_positions == sorted(section_positions)
    assert "Приветствие и представление" in report
    assert "Выявление потребности" in report
    assert "Понятность объяснения" in report
    assert "Следующие шаги и завершение" in report
    assert "| Приветствие и представление | выполнено | 10/10 |" in report
    assert "| Работа с возражением | не применимо | 0.0/10 |" in report


def test_weak_fixture_report_contains_expected_growth_areas_and_risk_flags() -> None:
    fixture = get_report_fixture("weak")
    report = evaluate_and_render_report(fixture.build_transcript())

    assert "Явные сильные стороны не выявлены." in report
    assert "Понятность объяснения: прямое объяснение решения, продукта или следующего шага" in report
    assert "- explanation_clarity: failed" in report
    assert "- script_checklist_compliance: failed" in report
    assert "- need_discovery: failed" in report
    assert "| Понятность объяснения | не выполнено | 0.0/15 |" in report


def test_critical_fixture_report_preserves_summary_shape_and_actions() -> None:
    fixture = get_report_fixture("critical")
    report = evaluate_and_render_report(fixture.build_transcript())

    assert "Краткий вывод: Качество звонка оценено как «критично»" in report
    assert "Усилить критерий «Вежливость и тон»" in report
    assert "| Вежливость и тон | не выполнено | 0.0/10 |" in report
    assert "- objection_handling: failed" in report
