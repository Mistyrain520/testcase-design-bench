"""Deterministic conversion of validated judge labels into numeric rewards."""

from __future__ import annotations

from .models import (
    CandidateDocument,
    CheckpointStatus,
    JudgeCheckpointResult,
    Rubric,
    ScoreReport,
)


STATUS_VALUES: dict[CheckpointStatus, float] = {
    CheckpointStatus.CORRECT: 1.0,
    CheckpointStatus.PARTIAL: 0.5,
    CheckpointStatus.WRONG: 0.0,
    CheckpointStatus.MISSING: 0.0,
}


def parse_judge_results(
    raw: dict, *, rubric: Rubric, candidate: CandidateDocument
) -> tuple[JudgeCheckpointResult, ...]:
    from .engine import parse_judge_response

    return parse_judge_response(raw, rubric=rubric, candidate=candidate)


def score_results(
    *, rubric: Rubric, results: tuple[JudgeCheckpointResult, ...]
) -> ScoreReport:
    by_id = {result.checkpoint_id: result for result in results}
    if set(by_id) != {point.id for point in rubric.points}:
        raise ValueError("Judge results do not match the rubric")

    scores: dict[str, float | int] = {}
    weighted_total = 0.0
    total_weight = sum(point.weight for point in rubric.points)
    correct_count = 0
    partial_count = 0
    wrong_count = 0
    missing_count = 0
    critical_gate = 1

    for point in rubric.points:
        result = by_id[point.id]
        value = STATUS_VALUES[result.status]
        scores[f"point_{point.id}"] = value
        weighted_total += point.weight * value
        if result.status is CheckpointStatus.CORRECT:
            correct_count += 1
        elif result.status is CheckpointStatus.PARTIAL:
            partial_count += 1
        elif result.status is CheckpointStatus.WRONG:
            wrong_count += 1
            if point.critical:
                critical_gate = 0
        else:
            missing_count += 1

    scores.update(
        {
            "checkpoint_coverage": round(weighted_total / total_weight, 6),
            "correct_points": correct_count,
            "partial_points": partial_count,
            "wrong_points": wrong_count,
            "missing_points": missing_count,
            "total_points": len(rubric.points),
            "critical_gate": critical_gate,
            "resolved": int(critical_gate == 1 and correct_count == len(rubric.points)),
        }
    )
    return ScoreReport(scores=scores, results=results)


def zero_report(rubric: Rubric, *, reason: str) -> ScoreReport:
    results = tuple(
        JudgeCheckpointResult(
            checkpoint_id=point.id,
            status=CheckpointStatus.MISSING,
            evidence_ids=(),
            reason=reason,
        )
        for point in rubric.points
    )
    return score_results(rubric=rubric, results=results)
