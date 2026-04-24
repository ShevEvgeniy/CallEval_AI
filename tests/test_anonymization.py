from types import SimpleNamespace

import pytest

import calleval_ai.anonymization as anonymization
from calleval_ai.anonymization import anonymize_text, anonymize_transcript
from calleval_ai.domain import PiiEntityType, SpeakerRole, Transcript, TranscriptTurn


def test_anonymize_text_masks_phone_email_and_repeated_values() -> None:
    text = (
        "Позвоните мне на +7 999 123-45-67 или напишите на ivan.petrov@example.com. "
        "Повторяю номер: +7 999 123-45-67."
    )

    anonymized, entities = anonymize_text(text)

    assert anonymized.count("[PHONE]") == 2
    assert "[EMAIL]" in anonymized
    assert all(entity.raw_value for entity in entities)
    assert sum(1 for entity in entities if entity.entity_type == PiiEntityType.PHONE) == 2
    assert sum(1 for entity in entities if entity.entity_type == PiiEntityType.EMAIL) == 1


def test_anonymize_text_can_use_openai_privacy_filter_backend(monkeypatch) -> None:
    class FakeRedactor:
        def redact(self, text: str):
            assert text == "Клиент Иван, телефон +7 999 123-45-67."
            return SimpleNamespace(
                text=text,
                detected_spans=(
                    SimpleNamespace(
                        label="private_person",
                        start=7,
                        end=11,
                        text="Иван",
                    ),
                    SimpleNamespace(
                        label="private_phone",
                        start=21,
                        end=37,
                        text="+7 999 123-45-67",
                    ),
                ),
            )

    monkeypatch.setattr(
        anonymization,
        "_get_opf_redactor",
        lambda checkpoint, device: FakeRedactor(),
    )

    anonymized, entities = anonymize_text(
        "Клиент Иван, телефон +7 999 123-45-67.",
        backend="opf",
    )

    assert anonymized == "Клиент [NAME], телефон [PHONE]."
    assert [entity.entity_type for entity in entities] == [
        PiiEntityType.NAME,
        PiiEntityType.PHONE,
    ]
    assert [entity.placeholder for entity in entities] == ["[NAME]", "[PHONE]"]


def test_anonymize_text_can_select_opf_backend_from_environment(monkeypatch) -> None:
    class FakeRedactor:
        def redact(self, text: str):
            assert text == "Email ivan@example.com."
            return SimpleNamespace(
                text=text,
                detected_spans=(
                    SimpleNamespace(
                        label="private_email",
                        start=6,
                        end=22,
                        text="ivan@example.com",
                    ),
                ),
            )

    monkeypatch.setenv(
        anonymization.ANONYMIZATION_BACKEND_ENV_VAR,
        anonymization.OPF_ANONYMIZATION_BACKEND,
    )
    monkeypatch.setattr(
        anonymization,
        "_get_opf_redactor",
        lambda checkpoint, device: FakeRedactor(),
    )

    anonymized, entities = anonymize_text("Email ivan@example.com.")

    assert anonymized == "Email [EMAIL]."
    assert len(entities) == 1
    assert entities[0].entity_type == PiiEntityType.EMAIL
    assert entities[0].placeholder == "[EMAIL]"


def test_anonymize_text_applies_opf_offsets_to_original_text(monkeypatch) -> None:
    class FakeRedactor:
        def redact(self, text: str):
            assert text == "Клиент Иван, телефон +7 999 123-45-67."
            return SimpleNamespace(
                text="OPF normalized output that must not be used for offsets.",
                detected_spans=(
                    SimpleNamespace(
                        label="private_person",
                        start=7,
                        end=11,
                        text="Иван",
                    ),
                    SimpleNamespace(
                        label="private_phone",
                        start=21,
                        end=37,
                        text="+7 999 123-45-67",
                    ),
                ),
            )

    monkeypatch.setattr(
        anonymization,
        "_get_opf_redactor",
        lambda checkpoint, device: FakeRedactor(),
    )

    anonymized, entities = anonymize_text(
        "Клиент Иван, телефон +7 999 123-45-67.",
        backend="opf",
    )

    assert anonymized == "Клиент [NAME], телефон [PHONE]."
    assert [entity.raw_value for entity in entities] == [
        "Иван",
        "+7 999 123-45-67",
    ]


def test_anonymize_text_rejects_unknown_backend() -> None:
    with pytest.raises(ValueError, match="Unsupported anonymization backend"):
        anonymize_text("Здравствуйте.", backend="unknown")


def test_anonymize_text_masks_contextual_name_order_and_address() -> None:
    text = (
        "Здравствуйте, меня зовут Иван Петров. "
        "Номер заказа AB-12345. "
        "Адрес доставки: ул. Ленина, дом 10, кв. 5."
    )

    anonymized, entities = anonymize_text(text)

    assert "меня зовут [NAME]" in anonymized
    assert "[ORDER_NUMBER]" in anonymized
    assert "[ADDRESS]" in anonymized
    assert {entity.entity_type for entity in entities} == {
        PiiEntityType.NAME,
        PiiEntityType.ORDER_NUMBER,
        PiiEntityType.ADDRESS,
    }


def test_anonymize_text_keeps_plain_words_after_order_context() -> None:
    text = "У нас заказ согласован, а заявка принята и передана менеджеру."

    anonymized, entities = anonymize_text(text)

    assert anonymized == text
    assert all(entity.entity_type != PiiEntityType.ORDER_NUMBER for entity in entities)


def test_anonymize_text_requires_identifier_like_order_value() -> None:
    text = "Заявка: согласование. Но номер заказа ZX-2024 уже присвоен."

    anonymized, entities = anonymize_text(text)

    assert "Заявка: согласование." in anonymized
    assert "номер заказа [ORDER_NUMBER]" in anonymized
    assert sum(1 for entity in entities if entity.entity_type == PiiEntityType.ORDER_NUMBER) == 1


def test_anonymize_text_preserves_non_sensitive_russian_text() -> None:
    text = "Здравствуйте. Подскажите, пожалуйста, сроки поставки и условия оплаты."

    anonymized, entities = anonymize_text(text)

    assert anonymized == text
    assert entities == ()


def test_pii_entities_include_placeholder_type_and_offsets() -> None:
    text = "Мой email: test.user@example.com."

    anonymized, entities = anonymize_text(text)

    assert anonymized == "Мой email: [EMAIL]."
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_type == PiiEntityType.EMAIL
    assert entity.placeholder == "[EMAIL]"
    assert entity.raw_value == "test.user@example.com"
    assert text[entity.start_offset : entity.end_offset] == entity.raw_value


def test_anonymize_transcript_preserves_structure_and_roles() -> None:
    transcript = Transcript(
        call_id="call-123",
        language="ru",
        source="synthetic",
        turns=(
            TranscriptTurn(
                speaker=SpeakerRole.CLIENT,
                text="Здравствуйте, меня зовут Мария. Мой номер +7 911 222-33-44.",
            ),
            TranscriptTurn(
                speaker=SpeakerRole.OPERATOR,
                text="Записал. Направим письмо на maria@example.com.",
            ),
        ),
    )

    anonymized_transcript, entities = anonymize_transcript(transcript)

    assert anonymized_transcript.call_id == transcript.call_id
    assert anonymized_transcript.language == transcript.language
    assert anonymized_transcript.source == transcript.source
    assert len(anonymized_transcript.turns) == len(transcript.turns)
    assert anonymized_transcript.turns[0].speaker == SpeakerRole.CLIENT
    assert anonymized_transcript.turns[1].speaker == SpeakerRole.OPERATOR
    assert "[NAME]" in anonymized_transcript.turns[0].text
    assert "[PHONE]" in anonymized_transcript.turns[0].text
    assert "[EMAIL]" in anonymized_transcript.turns[1].text
    assert len(entities) == 3
