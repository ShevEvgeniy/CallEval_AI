"""CLI report helpers for deterministic ASR quality sample manifests."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

from .asr_quality import AsrQualityMetrics, compare_transcripts, load_sample_metadata


@dataclass(frozen=True, slots=True)
class AsrQualitySampleResult:
    """Structured ASR quality result for one manifest sample."""

    sample_id: str
    expected_transcript_path: str
    recognized_transcript_path: str | None
    character_error_rate: float | None
    word_error_rate: float | None
    exact_match: bool
    notes: str
    error: str | None = None

    @classmethod
    def from_metrics(
        cls,
        *,
        sample_id: str,
        expected_transcript_path: Path,
        recognized_transcript_path: Path,
        metrics: AsrQualityMetrics,
        notes: str,
    ) -> "AsrQualitySampleResult":
        return cls(
            sample_id=sample_id,
            expected_transcript_path=str(expected_transcript_path),
            recognized_transcript_path=str(recognized_transcript_path),
            character_error_rate=metrics.character_error_rate,
            word_error_rate=metrics.word_error_rate,
            exact_match=metrics.exact_match,
            notes=notes,
        )


def build_asr_quality_report(
    manifest_path: str | Path,
    *,
    recognized_dir: str | Path | None = None,
) -> tuple[AsrQualitySampleResult, ...]:
    """Load a manifest and compute per-sample ASR quality results."""

    manifest = Path(manifest_path)
    manifest_dir = manifest.parent
    samples = load_sample_metadata(manifest)
    raw_samples = _load_raw_sample_entries(manifest)
    recognized_root = Path(recognized_dir) if recognized_dir is not None else None

    results: list[AsrQualitySampleResult] = []
    for sample in samples:
        raw_sample = raw_samples[sample.sample_id]
        expected_path = _resolve_manifest_path(manifest_dir, sample.expected_transcript_path)
        recognized_path = _resolve_recognized_path(
            manifest_dir=manifest_dir,
            sample_id=sample.sample_id,
            raw_sample=raw_sample,
            recognized_root=recognized_root,
        )

        if not expected_path.exists():
            results.append(
                _missing_result(
                    sample_id=sample.sample_id,
                    expected_path=expected_path,
                    recognized_path=recognized_path,
                    notes=sample.quality_notes,
                    error=f"missing expected transcript: {expected_path}",
                )
            )
            continue
        if recognized_path is None or not recognized_path.exists():
            results.append(
                _missing_result(
                    sample_id=sample.sample_id,
                    expected_path=expected_path,
                    recognized_path=recognized_path,
                    notes=sample.quality_notes,
                    error=f"missing recognized transcript: {recognized_path}",
                )
            )
            continue

        expected_text = expected_path.read_text(encoding="utf-8")
        recognized_text = recognized_path.read_text(encoding="utf-8")
        results.append(
            AsrQualitySampleResult.from_metrics(
                sample_id=sample.sample_id,
                expected_transcript_path=expected_path,
                recognized_transcript_path=recognized_path,
                metrics=compare_transcripts(expected_text, recognized_text),
                notes=sample.quality_notes,
            )
        )

    return tuple(results)


def render_text_summary(results: Sequence[AsrQualitySampleResult]) -> str:
    """Render a stable human-readable report for console output."""

    lines = ["ASR Quality Report", f"samples: {len(results)}"]
    for result in results:
        cer = _format_rate(result.character_error_rate)
        wer = _format_rate(result.word_error_rate)
        exact = "yes" if result.exact_match else "no"
        lines.extend(
            [
                "",
                f"sample_id: {result.sample_id}",
                f"  CER: {cer}",
                f"  WER: {wer}",
                f"  exact_match: {exact}",
                f"  notes: {result.notes}",
            ]
        )
        if result.error:
            lines.append(f"  error: {result.error}")
    return "\n".join(lines)


def results_to_json(results: Sequence[AsrQualitySampleResult]) -> str:
    """Serialize report results as UTF-8-safe JSON."""

    return json.dumps([asdict(result) for result in results], ensure_ascii=False, indent=2)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a deterministic ASR quality report.")
    parser.add_argument("--manifest", required=True, help="Path to UTF-8 ASR quality manifest JSON.")
    parser.add_argument(
        "--recognized-dir",
        help="Optional directory containing recognized transcripts named '<sample_id>.txt'.",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON instead of text.")
    args = parser.parse_args(argv)

    results = build_asr_quality_report(args.manifest, recognized_dir=args.recognized_dir)
    print(results_to_json(results) if args.json else render_text_summary(results))
    return 1 if any(result.error for result in results) else 0


def _load_raw_sample_entries(manifest_path: Path) -> dict[str, dict[str, Any]]:
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        item["sample_id"]: item
        for item in payload["samples"]
        if isinstance(item, dict) and isinstance(item.get("sample_id"), str)
    }


def _resolve_manifest_path(manifest_dir: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return manifest_dir / path


def _resolve_recognized_path(
    *,
    manifest_dir: Path,
    sample_id: str,
    raw_sample: dict[str, Any],
    recognized_root: Path | None,
) -> Path | None:
    if recognized_root is not None:
        return recognized_root / f"{sample_id}.txt"

    manifest_value = raw_sample.get("recognized_transcript_path")
    if isinstance(manifest_value, str) and manifest_value.strip():
        return _resolve_manifest_path(manifest_dir, manifest_value.strip())

    return manifest_dir / "recognized" / f"{sample_id}.txt"


def _missing_result(
    *,
    sample_id: str,
    expected_path: Path,
    recognized_path: Path | None,
    notes: str,
    error: str,
) -> AsrQualitySampleResult:
    return AsrQualitySampleResult(
        sample_id=sample_id,
        expected_transcript_path=str(expected_path),
        recognized_transcript_path=str(recognized_path) if recognized_path is not None else None,
        character_error_rate=None,
        word_error_rate=None,
        exact_match=False,
        notes=notes,
        error=error,
    )


def _format_rate(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.4f}"


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "AsrQualitySampleResult",
    "build_asr_quality_report",
    "main",
    "render_text_summary",
    "results_to_json",
]
