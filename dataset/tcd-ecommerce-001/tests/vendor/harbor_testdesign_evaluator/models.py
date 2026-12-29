"""Validated data models shared by the evaluator and rubric compiler."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class CandidateInputError(ValueError):
    """The agent deliverable is missing or malformed."""


class RubricError(ValueError):
    """The hidden rubric is malformed."""


class JudgeResponseError(ValueError):
    """The judge returned an unusable response."""


class JudgeInfrastructureError(RuntimeError):
    """The judge service could not be called reliably."""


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
    path: tuple[str, ...]
    scenario: str
    expected: str | None
    weight: int

    @classmethod
    def from_dict(cls, raw: Any) -> RubricPoint:
        if not isinstance(raw, dict):
            raise RubricError("Each rubric point must be an object")
        point_id = _required_rubric_text(raw.get("id"), "rubric point id")
        raw_path = raw.get("path")
        if not isinstance(raw_path, list) or not raw_path:
            raise RubricError(f"{point_id}.path must be a non-empty array")
        path = tuple(
            _required_rubric_text(item, f"{point_id}.path[{index}]")
            for index, item in enumerate(raw_path)
        )
        scenario = _required_rubric_text(raw.get("scenario"), f"{point_id}.scenario")
        raw_expected = raw.get("expected")
        if raw_expected is None or raw_expected == "":
            expected = None
        else:
            expected = _required_rubric_text(raw_expected, f"{point_id}.expected")
        weight = raw.get("weight")
        if isinstance(weight, bool) or not isinstance(weight, int) or weight <= 0:
            raise RubricError(f"{point_id}.weight must be a positive integer")
        return cls(
            id=point_id,
            path=path,
            scenario=scenario,
            expected=expected,
            weight=weight,
        )


@dataclass(frozen=True)
class Rubric:
    schema_version: str
    rubric_id: str
    title: str
    max_weight: int
    points: tuple[RubricPoint, ...]

    @classmethod
    def from_dict(cls, raw: Any) -> Rubric:
        if not isinstance(raw, dict):
            raise RubricError("Rubric must be a JSON object")
        version = _required_rubric_text(raw.get("schema_version"), "schema_version")
        if version != "1.0":
            raise RubricError(f"Unsupported rubric schema_version: {version!r}")
        rubric_id = _required_rubric_text(raw.get("id"), "id")
        title = _required_rubric_text(raw.get("title"), "title")
        raw_points = raw.get("points")
        if not isinstance(raw_points, list) or not raw_points:
            raise RubricError("'points' must be a non-empty array")
        points = tuple(RubricPoint.from_dict(item) for item in raw_points)
        ids = [point.id for point in points]
        if len(ids) != len(set(ids)):
            raise RubricError("Rubric point ids must be unique")
        criteria = [(point.scenario, point.expected) for point in points]
        if len(criteria) != len(set(criteria)):
            raise RubricError("Rubric points must have unique scenario/expected pairs")
        calculated_max_weight = sum(point.weight for point in points)
        max_weight = raw.get("max_weight")
        if (
            isinstance(max_weight, bool)
            or not isinstance(max_weight, int)
            or max_weight != calculated_max_weight
        ):
            raise RubricError(
                f"max_weight must equal the sum of point weights "
                f"({calculated_max_weight})"
            )
        return cls(
            schema_version=version,
            rubric_id=rubric_id,
            title=title,
            max_weight=max_weight,
            points=points,
        )


@dataclass(frozen=True)
class JudgePointResult:
    point_id: str
    matched: bool
    evidence_ids: tuple[str, ...]
    reason: str

    @classmethod
    def from_dict(cls, raw: Any) -> JudgePointResult:
        if not isinstance(raw, dict):
            raise JudgeResponseError("Each judge result must be an object")
        point_id = _required_judge_text(raw.get("point_id"), "point_id")
        matched = raw.get("matched")
        if not isinstance(matched, bool):
            raise JudgeResponseError(f"{point_id}.matched must be boolean")
        evidence_raw = raw.get("evidence_ids", [])
        if not isinstance(evidence_raw, list) or not all(
            isinstance(item, str) and item.strip() for item in evidence_raw
        ):
            raise JudgeResponseError(
                f"{point_id}.evidence_ids must be an array of non-empty strings"
            )
        reason = _required_judge_text(raw.get("reason"), f"{point_id}.reason")
        return cls(
            point_id=point_id,
            matched=matched,
            evidence_ids=tuple(item.strip() for item in evidence_raw),
            reason=reason,
        )


@dataclass(frozen=True)
class ScoreReport:
    score: float
    earned_weight: int
    max_weight: int
    matched_points: int
    total_points: int
    results: tuple[JudgePointResult, ...]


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
