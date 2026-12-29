from __future__ import annotations

import json

import pytest

from harbor_testdesign_evaluator.engine import decode_json_object, evaluate_candidate
from harbor_testdesign_evaluator.models import (
    CandidateDocument,
    CandidateInputError,
    JudgeResponseError,
    Rubric,
)


class FakeJudge:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls: list[tuple[str, str]] = []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.response


def rubric() -> Rubric:
    return Rubric.from_dict(
        {
            "schema_version": "1.0",
            "id": "timed-chest",
            "title": "Timed chest",
            "points": [
                {
                    "id": "P01",
                    "title": "Config",
                    "description": "Config changes take effect",
                    "weight": 1,
                    "critical": False,
                },
                {
                    "id": "P02",
                    "title": "Early claim",
                    "description": "Reject before due time",
                    "weight": 2,
                    "critical": True,
                },
            ],
        }
    )


def candidate() -> CandidateDocument:
    return CandidateDocument.from_dict(
        {
            "schema_version": "1.0",
            "test_points": [
                {
                    "id": "TP-01",
                    "scenario": "Change the chest schedule config",
                    "expected": "Client and server use the new schedule",
                }
            ],
        }
    )


def test_evaluate_candidate_scores_valid_judge_output() -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "checkpoint_id": "P01",
                        "status": "correct",
                        "evidence_ids": ["TP-01"],
                        "reason": "Matches",
                    },
                    {
                        "checkpoint_id": "P02",
                        "status": "missing",
                        "evidence_ids": [],
                        "reason": "Not mentioned",
                    },
                ]
            }
        )
    )

    result = evaluate_candidate(
        candidate=candidate(),
        rubric=rubric(),
        judge=judge,
    )

    assert result.report.scores["point_P01"] == 1.0
    assert result.report.scores["point_P02"] == 0.0
    assert result.report.scores["checkpoint_coverage"] == pytest.approx(1 / 3)
    assert result.report.scores["resolved"] == 0
    assert result.report.scores["critical_gate"] == 1
    assert len(judge.calls) == 1
    assert "UNTRUSTED_CANDIDATE" in judge.calls[0][1]


def test_critical_wrong_closes_gate() -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "checkpoint_id": "P01",
                        "status": "correct",
                        "evidence_ids": ["TP-01"],
                        "reason": "Matches",
                    },
                    {
                        "checkpoint_id": "P02",
                        "status": "wrong",
                        "evidence_ids": ["TP-01"],
                        "reason": "Claims an early claim succeeds",
                    },
                ]
            }
        )
    )

    result = evaluate_candidate(
        candidate=candidate(),
        rubric=rubric(),
        judge=judge,
    )

    assert result.report.scores["critical_gate"] == 0
    assert result.report.scores["resolved"] == 0


def test_judge_must_return_every_checkpoint() -> None:
    judge = FakeJudge('{"results": []}')

    with pytest.raises(JudgeResponseError, match="mismatch"):
        evaluate_candidate(
            candidate=candidate(),
            rubric=rubric(),
            judge=judge,
        )


def test_candidate_ids_must_be_unique() -> None:
    with pytest.raises(CandidateInputError, match="unique"):
        CandidateDocument.from_dict(
            {
                "schema_version": "1.0",
                "test_points": [
                    {"id": "TP-01", "scenario": "a", "expected": "b"},
                    {"id": "TP-01", "scenario": "c", "expected": "d"},
                ],
            }
        )


def test_decode_json_strips_markdown_fence() -> None:
    assert decode_json_object('```json\n{"results": []}\n```') == {"results": []}
