"""Comparison helpers for deterministic vs optional OPF anonymization."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

from .anonymization import (
    DETERMINISTIC_ANONYMIZATION_BACKEND,
    OPF_ANONYMIZATION_BACKEND,
    anonymize_text,
)
from .domain import PiiEntity


@dataclass(frozen=True, slots=True)
class AnonymizationEvalSample:
    """Approved text-only anonymization evaluation sample metadata."""

    sample_id: str
    text_path: str
    expected_observations: tuple[str, ...]
    review_focus: str


@dataclass(frozen=True, slots=True)
class BackendEvalResult:
    """Anonymization output for a single backend."""

    backend: str
    anonymized_text: str | None
    entity_summaries: tuple[str, ...]
    error: str | None = None


@dataclass(frozen=True, slots=True)
class AnonymizationEvalResult:
    """Side-by-side anonymization comparison for one approved sample."""

    sample_id: str
    text_path: str
    source_text: str
    expected_observations: tuple[str, ...]
    review_focus: str
    deterministic: BackendEvalResult
    opf: BackendEvalResult | None
    difference_notes: tuple[str, ...]


def load_anonymization_eval_samples(
    manifest_path: str | Path,
) -> tuple[AnonymizationEvalSample, ...]:
    """Load the approved anonymization evaluation manifest."""

    manifest = Path(manifest_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    samples = payload.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("manifest must contain a non-empty 'samples' list.")

    loaded: list[AnonymizationEvalSample] = []
    for item in samples:
        if not isinstance(item, dict):
            raise ValueError("each manifest sample must be an object.")
        sample_id = _require_non_empty_string(item.get("sample_id"), "sample_id")
        text_path = _require_non_empty_string(item.get("text_path"), "text_path")
        review_focus = _require_non_empty_string(item.get("review_focus"), "review_focus")
        observations = item.get("expected_observations")
        if not isinstance(observations, list) or not observations:
            raise ValueError(
                f"sample {sample_id!r} must contain a non-empty 'expected_observations' list."
            )
        loaded.append(
            AnonymizationEvalSample(
                sample_id=sample_id,
                text_path=text_path,
                expected_observations=tuple(
                    _require_non_empty_string(value, "expected_observations item")
                    for value in observations
                ),
                review_focus=review_focus,
            )
        )
    return tuple(loaded)


def build_anonymization_eval_report(
    manifest_path: str | Path,
    *,
    include_opf: bool = False,
) -> tuple[AnonymizationEvalResult, ...]:
    """Build a stable side-by-side anonymization evaluation report."""

    manifest = Path(manifest_path)
    manifest_dir = manifest.parent
    samples = load_anonymization_eval_samples(manifest)
    results: list[AnonymizationEvalResult] = []

    for sample in samples:
        text_path = _resolve_manifest_path(manifest_dir, sample.text_path)
        source_text = text_path.read_text(encoding="utf-8")
        deterministic = _run_backend(
            source_text,
            backend=DETERMINISTIC_ANONYMIZATION_BACKEND,
        )
        opf = (
            _run_backend(source_text, backend=OPF_ANONYMIZATION_BACKEND)
            if include_opf
            else None
        )
        results.append(
            AnonymizationEvalResult(
                sample_id=sample.sample_id,
                text_path=str(text_path),
                source_text=source_text,
                expected_observations=sample.expected_observations,
                review_focus=sample.review_focus,
                deterministic=deterministic,
                opf=opf,
                difference_notes=_build_difference_notes(deterministic, opf),
            )
        )

    return tuple(results)


def render_text_summary(results: Sequence[AnonymizationEvalResult]) -> str:
    """Render a stable human-readable comparison summary."""

    includes_opf = any(result.opf is not None for result in results)
    lines = [
        "Anonymization Evaluation Report",
        f"samples: {len(results)}",
        f"opf_included: {'yes' if includes_opf else 'no'}",
    ]
    for result in results:
        lines.extend(
            [
                "",
                f"sample_id: {result.sample_id}",
                f"  text_path: {result.text_path}",
                f"  review_focus: {result.review_focus}",
                f"  source_text: {result.source_text}",
                "  expected_observations:",
            ]
        )
        for observation in result.expected_observations:
            lines.append(f"    - {observation}")
        lines.extend(_render_backend_block("deterministic", result.deterministic))
        if result.opf is not None:
            lines.extend(_render_backend_block("opf", result.opf))
        lines.append("  differences:")
        for note in result.difference_notes:
            lines.append(f"    - {note}")
    return "\n".join(lines)


def results_to_json(results: Sequence[AnonymizationEvalResult]) -> str:
    """Serialize report results as UTF-8-safe JSON."""

    return json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare deterministic anonymization against optional OPF."
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to UTF-8 anonymization evaluation manifest JSON.",
    )
    parser.add_argument(
        "--include-opf",
        action="store_true",
        help="Also run the optional OPF backend for local/manual comparison.",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON instead of text.")
    args = parser.parse_args(argv)

    results = build_anonymization_eval_report(args.manifest, include_opf=args.include_opf)
    print(results_to_json(results) if args.json else render_text_summary(results))
    return 1 if args.include_opf and any(result.opf and result.opf.error for result in results) else 0


def _resolve_manifest_path(manifest_dir: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return manifest_dir / path


def _run_backend(text: str, *, backend: str) -> BackendEvalResult:
    try:
        anonymized_text, entities = anonymize_text(text, backend=backend)
    except Exception as exc:
        return BackendEvalResult(
            backend=backend,
            anonymized_text=None,
            entity_summaries=(),
            error=str(exc),
        )
    return BackendEvalResult(
        backend=backend,
        anonymized_text=anonymized_text,
        entity_summaries=tuple(_summarize_entity(entity) for entity in entities),
    )


def _summarize_entity(entity: PiiEntity) -> str:
    start = "?" if entity.start_offset is None else str(entity.start_offset)
    end = "?" if entity.end_offset is None else str(entity.end_offset)
    raw_value = "" if entity.raw_value is None else entity.raw_value
    return (
        f"{entity.entity_type.value}:{entity.placeholder}:{start}-{end}:{raw_value}"
    )


def _build_difference_notes(
    deterministic: BackendEvalResult,
    opf: BackendEvalResult | None,
) -> tuple[str, ...]:
    if opf is None:
        return ("OPF not requested for this run.",)
    if opf.error:
        return (f"OPF unavailable: {opf.error}",)

    notes: list[str] = []
    deterministic_entities = set(deterministic.entity_summaries)
    opf_entities = set(opf.entity_summaries)

    only_deterministic = sorted(deterministic_entities - opf_entities)
    only_opf = sorted(opf_entities - deterministic_entities)

    if deterministic.anonymized_text != opf.anonymized_text:
        notes.append("Anonymized text differs between deterministic and OPF backends.")
    if only_deterministic:
        notes.append("Deterministic-only entities: " + "; ".join(only_deterministic))
    if only_opf:
        notes.append("OPF-only entities: " + "; ".join(only_opf))
    if not notes:
        notes.append("No masking differences detected between deterministic and OPF.")
    return tuple(notes)


def _render_backend_block(label: str, result: BackendEvalResult) -> list[str]:
    lines = [f"  {label}:"]
    if result.error:
        lines.append(f"    error: {result.error}")
        return lines
    lines.append(f"    anonymized_text: {result.anonymized_text}")
    lines.append("    entities:")
    if result.entity_summaries:
        for item in result.entity_summaries:
            lines.append(f"      - {item}")
    else:
        lines.append("      - none")
    return lines


def _require_non_empty_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "AnonymizationEvalResult",
    "AnonymizationEvalSample",
    "BackendEvalResult",
    "build_anonymization_eval_report",
    "load_anonymization_eval_samples",
    "main",
    "render_text_summary",
    "results_to_json",
]
