"""Judge invocation, strict response validation and deterministic scoring."""

from __future__ import annotations

import json
from dataclasses import dataclass

from .judge import JudgeClient
from .models import (
    CandidateDocument,
    JudgeCheckpointResult,
    JudgeResponseError,
    Rubric,
    ScoreReport,
)
from .prompt import build_judge_messages
from .scoring import score_results


@dataclass(frozen=True)
class Evaluation:
    report: ScoreReport
    raw_judge_response: str


def evaluate_candidate(
    *, candidate: CandidateDocument, rubric: Rubric, judge: JudgeClient
) -> Evaluation:
    system_prompt, user_prompt = build_judge_messages(rubric, candidate)
    raw_response = judge.complete(system_prompt, user_prompt)
    raw_object = decode_json_object(raw_response)
    results = parse_judge_response(
        raw_object,
        rubric=rubric,
        candidate=candidate,
    )
    return Evaluation(
        report=score_results(rubric=rubric, results=results),
        raw_judge_response=raw_response,
    )


def decode_json_object(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1]).strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise JudgeResponseError("Judge response is not valid JSON") from exc
    if not isinstance(value, dict):
        raise JudgeResponseError("Judge response must be a JSON object")
    return value


def parse_judge_response(
    raw: dict, *, rubric: Rubric, candidate: CandidateDocument
) -> tuple[JudgeCheckpointResult, ...]:
    raw_results = raw.get("results")
    if not isinstance(raw_results, list):
        raise JudgeResponseError("Judge response must contain a results array")
    results = tuple(JudgeCheckpointResult.from_dict(item) for item in raw_results)
    expected_ids = {point.id for point in rubric.points}
    actual_ids = [result.checkpoint_id for result in results]
    if len(actual_ids) != len(set(actual_ids)):
        raise JudgeResponseError("Judge returned duplicate checkpoint ids")
    if set(actual_ids) != expected_ids:
        missing = sorted(expected_ids - set(actual_ids))
        extra = sorted(set(actual_ids) - expected_ids)
        raise JudgeResponseError(
            f"Judge checkpoint ids mismatch; missing={missing}, extra={extra}"
        )
    candidate_ids = {point.id for point in candidate.test_points}
    for result in results:
        unknown = sorted(set(result.evidence_ids) - candidate_ids)
        if unknown:
            raise JudgeResponseError(
                f"{result.checkpoint_id} cites unknown evidence ids: {unknown}"
            )
        if result.status.value != "missing" and not result.evidence_ids:
            raise JudgeResponseError(
                f"{result.checkpoint_id} is {result.status.value} but cites no evidence"
            )
        if result.status.value == "missing" and result.evidence_ids:
            raise JudgeResponseError(
                f"{result.checkpoint_id} is missing but cites evidence"
            )
    return results
