"""Deterministic conversion of binary judge matches into a 100-point score."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from .models import (
    CandidateDocument,
    JudgePointResult,
    Rubric,
    ScoreReport,
)


def parse_judge_results(
    raw: dict, *, rubric: Rubric, candidate: CandidateDocument
) -> tuple[JudgePointResult, ...]:
    from .engine import parse_judge_response

    return parse_judge_response(raw, rubric=rubric, candidate=candidate)


def score_results(
    *, rubric: Rubric, results: tuple[JudgePointResult, ...]
) -> ScoreReport:
    by_id = {result.point_id: result for result in results}
    if set(by_id) != {point.id for point in rubric.points}:
        raise ValueError("Judge results do not match the rubric")

    earned_weight = 0
    matched_points = 0
    for point in rubric.points:
        if by_id[point.id].matched:
            earned_weight += point.weight
            matched_points += 1

    raw_score = Decimal(earned_weight) * Decimal(100) / Decimal(rubric.max_weight)
    score = float(raw_score.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return ScoreReport(
        score=score,
        earned_weight=earned_weight,
        max_weight=rubric.max_weight,
        matched_points=matched_points,
        total_points=len(rubric.points),
        results=results,
    )


def zero_report(rubric: Rubric, *, reason: str) -> ScoreReport:
    results = tuple(
        JudgePointResult(
            point_id=point.id,
            matched=False,
            evidence_ids=(),
            reason=reason,
        )
        for point in rubric.points
    )
    return score_results(rubric=rubric, results=results)
