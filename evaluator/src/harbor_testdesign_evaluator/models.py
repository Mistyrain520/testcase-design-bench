"""Validated data models shared by the evaluator and CLI."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any


class CandidateInputError(ValueError):
    """The agent deliverable is missing or malformed."""


class RubricError(ValueError):
    """The hidden rubric is malformed."""


class JudgeResponseError(ValueError):
    """The judge returned an unusable response."""


class JudgeInfrastructureError(RuntimeError):
    """The judge service could not be called reliably."""


class CheckpointStatus(str, Enum):
    CORRECT = "correct"
    PARTIAL = "partial"
    WRONG = "wrong"
    MISSING = "missing"


@dataclass(frozen=True)
class CandidatePoint:
    id: str
    scenario: str
    expected: str

    @classmethod
    def from_dict(cls, raw: Any) -> CandidatePoint:
        if not isinstance(raw, dict):
            raise CandidateInputError("Each candidate test point must be an object")
        point_id = _required_candidate_text(raw.get("id"), "candidate point id")
        scenario = _required_candidate_text(raw.get("scenario"), f"{point_id}.scenario")
        expected = _required_candidate_text(raw.get("expected"), f"{point_id}.expected")
        return cls(id=point_id, scenario=scenario, expected=expected)


@dataclass(frozen=True)
class CandidateDocument:
    schema_version: str
    test_points: tuple[CandidatePoint, ...]

    @classmethod
    def from_dict(cls, raw: Any) -> CandidateDocument:
        if not isinstance(raw, dict):
            raise CandidateInputError("Candidate document must be a JSON object")
        version = _required_candidate_text(raw.get("schema_version"), "schema_version")
        if version != "1.0":
            raise CandidateInputError(
                f"Unsupported candidate schema_version: {version!r}"
            )
        raw_points = raw.get("test_points")
        if not isinstance(raw_points, list):
            raise CandidateInputError("'test_points' must be an array")
        points = tuple(CandidatePoint.from_dict(item) for item in raw_points)
        ids = [point.id for point in points]
        if len(ids) != len(set(ids)):
            raise CandidateInputError("Candidate test point ids must be unique")
        return cls(schema_version=version, test_points=points)


@dataclass(frozen=True)
class RubricPoint:
    id: str
    title: str
    description: str
    weight: float = 1.0
    critical: bool = False

    @classmethod
    def from_dict(cls, raw: Any) -> RubricPoint:
        if not isinstance(raw, dict):
            raise RubricError("Each rubric point must be an object")
        point_id = _required_rubric_text(raw.get("id"), "rubric point id")
        title = _required_rubric_text(raw.get("title"), f"{point_id}.title")
        description = _required_rubric_text(
            raw.get("description"), f"{point_id}.description"
        )
        weight_raw = raw.get("weight", 1.0)
        if isinstance(weight_raw, bool) or not isinstance(weight_raw, (int, float)):
            raise RubricError(f"{point_id}.weight must be numeric")
        weight = float(weight_raw)
        if not math.isfinite(weight) or weight <= 0:
            raise RubricError(f"{point_id}.weight must be a finite positive number")
        critical = raw.get("critical", False)
        if not isinstance(critical, bool):
            raise RubricError(f"{point_id}.critical must be boolean")
        return cls(
            id=point_id,
            title=title,
            description=description,
            weight=weight,
            critical=critical,
        )


@dataclass(frozen=True)
class Rubric:
    schema_version: str
    rubric_id: str
    title: str
    points: tuple[RubricPoint, ...]

    @classmethod
    def from_dict(cls, raw: Any) -> Rubric:
        if not isinstance(raw, dict):
            raise RubricError("Rubric must be a JSON object")
        version = _required_rubric_text(raw.get("schema_version"), "schema_version")
        if version != "1.0":
            raise RubricError(f"Unsupported rubric schema_version: {version!r}")
        rubric_id = _required_rubric_text(raw.get("id"), "rubric id")
        title = _required_rubric_text(raw.get("title"), "rubric title")
        raw_points = raw.get("points")
        if not isinstance(raw_points, list) or not raw_points:
            raise RubricError("'points' must be a non-empty array")
        points = tuple(RubricPoint.from_dict(item) for item in raw_points)
        ids = [point.id for point in points]
        if len(ids) != len(set(ids)):
            raise RubricError("Rubric checkpoint ids must be unique")
        return cls(
            schema_version=version,
            rubric_id=rubric_id,
            title=title,
            points=points,
        )


@dataclass(frozen=True)
class JudgeCheckpointResult:
    checkpoint_id: str
    status: CheckpointStatus
    evidence_ids: tuple[str, ...]
    reason: str

    @classmethod
    def from_dict(cls, raw: Any) -> JudgeCheckpointResult:
        if not isinstance(raw, dict):
            raise JudgeResponseError("Each checkpoint result must be an object")
        checkpoint_id = _required_judge_text(raw.get("checkpoint_id"), "checkpoint_id")
        status_raw = _required_judge_text(raw.get("status"), "status")
        try:
            status = CheckpointStatus(status_raw)
        except ValueError as exc:
            raise JudgeResponseError(
                f"Unsupported checkpoint status for {checkpoint_id}: {status_raw!r}"
            ) from exc
        evidence_raw = raw.get("evidence_ids", [])
        if not isinstance(evidence_raw, list) or not all(
            isinstance(item, str) and item.strip() for item in evidence_raw
        ):
            raise JudgeResponseError(
                f"{checkpoint_id}.evidence_ids must be an array of non-empty strings"
            )
        reason = _required_judge_text(raw.get("reason"), f"{checkpoint_id}.reason")
        return cls(
            checkpoint_id=checkpoint_id,
            status=status,
            evidence_ids=tuple(item.strip() for item in evidence_raw),
            reason=reason,
        )


@dataclass(frozen=True)
class ScoreReport:
    scores: dict[str, float | int]
    results: tuple[JudgeCheckpointResult, ...]


def _required_candidate_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CandidateInputError(f"{label} must be a non-empty string")
    return value.strip()


def _required_rubric_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RubricError(f"{label} must be a non-empty string")
    return value.strip()


def _required_judge_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise JudgeResponseError(f"{label} must be a non-empty string")
    return value.strip()
