"""Local file-based export helpers for completed evaluation results."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from .domain import CallEvaluationResult, ReportSummary, Transcript

DEFAULT_EXPORT_ROOT = Path("data/exports")
_SAFE_PATH_CHARS_RE = re.compile(r"[^A-Za-z0-9._-]+")
_SEPARATOR_RE = re.compile(r"[-_.]{2,}")


@dataclass(frozen=True, slots=True)
class ResultExportPaths:
    """Filesystem paths for one exported result bundle."""

    bundle_dir: Path
    manifest_path: Path
    anonymized_transcript_path: Path
    evaluation_result_path: Path
    report_summary_path: Path
    manager_report_path: Path


def export_result_bundle(
    *,
    transcript: Transcript,
    anonymized_transcript: Transcript,
    evaluation_result: CallEvaluationResult,
    report_summary: ReportSummary,
    rendered_manager_report: str,
    export_root: Path | str = DEFAULT_EXPORT_ROOT,
    exported_at: datetime | None = None,
    overwrite: bool = False,
) -> ResultExportPaths:
    """Write one deterministic result bundle to the local export history."""

    if evaluation_result.call_id != transcript.call_id:
        raise ValueError("evaluation_result.call_id must match transcript.call_id.")
    if report_summary.call_id != transcript.call_id:
        raise ValueError("report_summary.call_id must match transcript.call_id.")
    if anonymized_transcript.call_id != transcript.call_id:
        raise ValueError("anonymized_transcript.call_id must match transcript.call_id.")

    resolved_timestamp = _normalize_timestamp(exported_at)
    paths = build_result_export_paths(
        call_id=transcript.call_id,
        exported_at=resolved_timestamp,
        export_root=export_root,
    )

    if paths.bundle_dir.exists() and not overwrite:
        raise FileExistsError(
            f"Result export bundle already exists: {paths.bundle_dir}. "
            "Pass overwrite=True to replace it."
        )

    paths.bundle_dir.mkdir(parents=True, exist_ok=True)

    _write_json(
        paths.manifest_path,
        {
            "call_id": transcript.call_id,
            "language": transcript.language,
            "exported_at": _format_timestamp(resolved_timestamp),
            "artifacts": {
                "anonymized_transcript": paths.anonymized_transcript_path.name,
                "evaluation_result": paths.evaluation_result_path.name,
                "report_summary": paths.report_summary_path.name,
                "manager_report": paths.manager_report_path.name,
            },
        },
    )
    paths.anonymized_transcript_path.write_text(
        render_transcript_text(anonymized_transcript),
        encoding="utf-8",
    )
    _write_json(paths.evaluation_result_path, _to_jsonable(evaluation_result))
    _write_json(paths.report_summary_path, _to_jsonable(report_summary))
    paths.manager_report_path.write_text(rendered_manager_report, encoding="utf-8")

    return paths


def build_result_export_paths(
    *,
    call_id: str,
    exported_at: datetime,
    export_root: Path | str = DEFAULT_EXPORT_ROOT,
) -> ResultExportPaths:
    """Build deterministic export paths for one call result bundle."""

    timestamp = _normalize_timestamp(exported_at)
    safe_call_id = normalize_call_id_for_path(call_id)
    root_path = Path(export_root)
    timestamp_token = _format_path_timestamp(timestamp)
    bundle_dir = (
        root_path
        / timestamp.strftime("%Y")
        / timestamp.strftime("%m")
        / timestamp.strftime("%d")
        / f"{timestamp_token}_{safe_call_id}"
    )
    return ResultExportPaths(
        bundle_dir=bundle_dir,
        manifest_path=bundle_dir / "manifest.json",
        anonymized_transcript_path=bundle_dir / "anonymized_transcript.txt",
        evaluation_result_path=bundle_dir / "evaluation_result.json",
        report_summary_path=bundle_dir / "report_summary.json",
        manager_report_path=bundle_dir / "manager_report.md",
    )


def normalize_call_id_for_path(call_id: str) -> str:
    """Convert a call id into a deterministic filesystem-safe token."""

    if not isinstance(call_id, str):
        raise TypeError("call_id must be a string.")
    normalized = call_id.strip()
    if not normalized:
        raise ValueError("call_id must not be empty.")
    safe = _SAFE_PATH_CHARS_RE.sub("-", normalized)
    safe = _SEPARATOR_RE.sub("-", safe).strip("-._")
    return safe or "call"


def render_transcript_text(transcript: Transcript) -> str:
    """Render a transcript into the standard one-line-per-turn text format."""

    return "\n".join(f"{turn.speaker.value}: {turn.text}" for turn in transcript.turns)


def _normalize_timestamp(value: datetime | None) -> datetime:
    active_value = value or datetime.now(timezone.utc)
    if active_value.tzinfo is None:
        active_value = active_value.replace(tzinfo=timezone.utc)
    return active_value.astimezone(timezone.utc).replace(microsecond=0)


def _format_timestamp(value: datetime) -> str:
    return _normalize_timestamp(value).isoformat().replace("+00:00", "Z")


def _format_path_timestamp(value: datetime) -> str:
    return _normalize_timestamp(value).strftime("%Y%m%dT%H%M%SZ")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _to_jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return _to_jsonable(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


__all__ = [
    "DEFAULT_EXPORT_ROOT",
    "ResultExportPaths",
    "build_result_export_paths",
    "export_result_bundle",
    "normalize_call_id_for_path",
    "render_transcript_text",
]
