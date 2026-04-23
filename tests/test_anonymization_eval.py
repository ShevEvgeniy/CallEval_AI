import json
import os
import subprocess
import sys
from pathlib import Path

from calleval_ai.anonymization_eval import (
    build_anonymization_eval_report,
    load_anonymization_eval_samples,
    main,
    render_text_summary,
    results_to_json,
)


def _write_manifest(tmp_path: Path, sample_text: str = "Клиент Иван, телефон +7 999 123-45-67.") -> Path:
    (tmp_path / "texts").mkdir()
    (tmp_path / "texts" / "ru-anon-001.txt").write_text(sample_text, encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "samples": [
                    {
                        "sample_id": "ru-anon-001",
                        "text_path": "texts/ru-anon-001.txt",
                        "expected_observations": [
                            "Телефон должен быть замаскирован.",
                            "Имя должно остаться предметом ручной проверки при сравнении бэкендов.",
                        ],
                        "review_focus": "Проверка ширины маскирования имени и телефона.",
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest_path


def test_load_anonymization_eval_samples_reads_manifest(tmp_path: Path) -> None:
    samples = load_anonymization_eval_samples(_write_manifest(tmp_path))

    assert len(samples) == 1
    assert samples[0].sample_id == "ru-anon-001"
    assert samples[0].text_path == "texts/ru-anon-001.txt"
    assert samples[0].expected_observations[0] == "Телефон должен быть замаскирован."


def test_build_anonymization_eval_report_runs_deterministic_by_default(tmp_path: Path) -> None:
    results = build_anonymization_eval_report(_write_manifest(tmp_path))

    assert len(results) == 1
    result = results[0]
    assert result.deterministic.error is None
    assert "[PHONE]" in result.deterministic.anonymized_text
    assert result.opf is None
    assert result.difference_notes == ("OPF not requested for this run.",)


def test_build_anonymization_eval_report_captures_fake_opf_differences(
    tmp_path: Path, monkeypatch
) -> None:
    from calleval_ai import anonymization_eval

    def fake_anonymize_text(text: str, *, backend: str | None = None):
        if backend == "opf":
            return "Клиент [NAME], телефон [PHONE].", ()
        return "Клиент Иван, телефон [PHONE].", ()

    monkeypatch.setattr(anonymization_eval, "anonymize_text", fake_anonymize_text)

    result = build_anonymization_eval_report(_write_manifest(tmp_path), include_opf=True)[0]

    assert result.opf is not None
    assert "Anonymized text differs" in result.difference_notes[0]


def test_build_anonymization_eval_report_reports_opf_runtime_error(
    tmp_path: Path, monkeypatch
) -> None:
    from calleval_ai import anonymization_eval

    def fake_anonymize_text(text: str, *, backend: str | None = None):
        if backend == "opf":
            raise RuntimeError("optional opf package is not installed")
        return text, ()

    monkeypatch.setattr(anonymization_eval, "anonymize_text", fake_anonymize_text)

    result = build_anonymization_eval_report(_write_manifest(tmp_path), include_opf=True)[0]

    assert result.opf is not None
    assert result.opf.error == "optional opf package is not installed"
    assert result.difference_notes == (
        "OPF unavailable: optional opf package is not installed",
    )


def test_render_text_summary_includes_required_fields(tmp_path: Path) -> None:
    result = build_anonymization_eval_report(_write_manifest(tmp_path))[0]

    output = render_text_summary([result])

    assert "sample_id: ru-anon-001" in output
    assert "review_focus: Проверка ширины маскирования имени и телефона." in output
    assert "deterministic:" in output
    assert "OPF not requested for this run." in output


def test_results_to_json_preserves_russian_text(tmp_path: Path) -> None:
    payload = json.loads(results_to_json(build_anonymization_eval_report(_write_manifest(tmp_path))))

    assert payload[0]["expected_observations"][0] == "Телефон должен быть замаскирован."


def test_cli_main_returns_nonzero_when_explicit_opf_fails(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from calleval_ai import anonymization_eval

    def fake_build_report(manifest_path: str | Path, *, include_opf: bool = False):
        assert include_opf is True
        return build_anonymization_eval_report(manifest_path, include_opf=True)

    def fake_anonymize_text(text: str, *, backend: str | None = None):
        if backend == "opf":
            raise RuntimeError("opf unavailable")
        return text, ()

    monkeypatch.setattr(anonymization_eval, "anonymize_text", fake_anonymize_text)
    monkeypatch.setattr(anonymization_eval, "build_anonymization_eval_report", fake_build_report)

    exit_code = main(["--manifest", str(_write_manifest(tmp_path)), "--include-opf"])

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "opf unavailable" in output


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
            "calleval_ai.anonymization_eval",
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
    assert payload[0]["sample_id"] == "ru-anon-001"
    assert payload[0]["opf"] is None
