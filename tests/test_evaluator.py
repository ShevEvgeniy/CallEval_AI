from calleval_ai.domain import CriterionStatus, SpeakerRole, Transcript, TranscriptTurn
from calleval_ai.evaluator import evaluate_transcript


def _transcript(*turns: tuple[SpeakerRole, str], language: str = "ru") -> Transcript:
    # Keep synthetic Russian fixtures in normal UTF-8 Cyrillic text.
    return Transcript(
        call_id="call-1",
        language=language,
        turns=tuple(
            TranscriptTurn(speaker=speaker, text=text)
            for speaker, text in turns
        ),
    )


def _result_map(transcript: Transcript):
    evaluation = evaluate_transcript(transcript)
    by_id = {item.criterion_id: item for item in evaluation.criterion_results}
    return evaluation, by_id


def test_evaluator_passes_greeting_and_closing_when_evidence_exists() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "Здравствуйте, меня зовут Анна, компания Гипер. Звоню по вашему запросу."),
        (SpeakerRole.CLIENT, "Добрый день, мне нужно оборудование для нового офиса."),
        (SpeakerRole.OPERATOR, "Подскажите, пожалуйста, какое количество вам нужно и когда нужна доставка?"),
        (SpeakerRole.CLIENT, "Нужно десять столов к следующей неделе."),
        (SpeakerRole.OPERATOR, "Если я правильно понимаю, вам нужно десять столов к следующей неделе. Я отправлю расчет сегодня. Спасибо за звонок, до свидания."),
    )

    _, results = _result_map(transcript)

    assert results["greeting_identification"].status == CriterionStatus.PASSED
    assert results["next_steps_closing"].status == CriterionStatus.PASSED
    assert results["script_checklist_compliance"].status == CriterionStatus.PASSED


def test_evaluator_fails_greeting_when_call_opens_abruptly() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "По вашему запросу могу сразу назвать цену на поставку."),
        (SpeakerRole.CLIENT, "Я хотел понять сроки доставки."),
        (SpeakerRole.OPERATOR, "Доставка будет завтра."),
    )

    _, results = _result_map(transcript)
    greeting = results["greeting_identification"]

    assert greeting.status == CriterionStatus.FAILED
    assert "профессиональное приветствие в начале разговора" in greeting.missing_elements


def test_not_applicable_no_longer_awards_full_score_by_default() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?"),
        (SpeakerRole.CLIENT, "Мне нужно обновить адрес доставки."),
        (SpeakerRole.OPERATOR, "Подскажите, пожалуйста, новый адрес, и я внесу изменения сегодня. Спасибо."),
    )

    evaluation, results = _result_map(transcript)
    objection_result = results["objection_handling"]

    assert objection_result.status == CriterionStatus.NOT_APPLICABLE
    assert objection_result.score == 0
    assert evaluation.total_score < evaluation.max_score


def test_evaluator_attaches_evidence_with_turn_indexes() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "Здравствуйте, меня зовут Анна, компания Гипер. Звоню по вашему запросу."),
        (SpeakerRole.CLIENT, "Мне нужна стоимость."),
        (SpeakerRole.OPERATOR, "Подскажите, пожалуйста, какое количество вам нужно?"),
        (SpeakerRole.CLIENT, "Пять единиц."),
        (SpeakerRole.OPERATOR, "Я отправлю расчет сегодня. До свидания."),
    )

    _, results = _result_map(transcript)
    greeting = results["greeting_identification"]

    assert greeting.evidence
    assert greeting.evidence[0].turn_index == 0
    assert greeting.evidence[0].quote.startswith("Здравствуйте")


def test_unsupported_language_raises_clear_error() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "Hello, this is Anna from Hyper Support. How can I help?"),
        language="en",
    )

    try:
        evaluate_transcript(transcript)
    except ValueError as exc:
        message = str(exc)
    else:
        raise AssertionError("ValueError was not raised for unsupported language.")

    assert "Unsupported transcript language: en" in message
    assert "supports only 'ru'" in message


def test_call_evaluation_result_aggregates_scores_consistently_after_na_change() -> None:
    transcript = _transcript(
        (SpeakerRole.OPERATOR, "Здравствуйте, меня зовут Анна, компания Гипер. Чем могу помочь?"),
        (SpeakerRole.CLIENT, "Для меня это слишком дорого."),
        (SpeakerRole.OPERATOR, "Понимаю вас. Могу предложить более легкий вариант и отправить расчет сегодня."),
        (SpeakerRole.CLIENT, "Да, такой вариант подойдет."),
        (SpeakerRole.OPERATOR, "Я отправлю детали сегодня. Спасибо за звонок, до свидания."),
    )

    evaluation, results = _result_map(transcript)

    assert evaluation.total_score == sum(item.score for item in evaluation.criterion_results)
    assert evaluation.max_score == sum(item.max_score for item in evaluation.criterion_results)
    assert results["objection_handling"].status == CriterionStatus.PASSED
    assert evaluation.total_score < evaluation.max_score
