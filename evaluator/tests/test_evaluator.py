from __future__ import annotations

import json

import pytest
from harbor_testdesign_evaluator.cli import main as cli_main
from harbor_testdesign_evaluator.engine import decode_json_object, evaluate_candidate
from harbor_testdesign_evaluator.judge import OpenAICompatibleJudge
from harbor_testdesign_evaluator.models import (
    CandidateDocument,
    CandidateInputError,
    JudgeResponseError,
    Rubric,
)
from harbor_testdesign_evaluator.prompt import build_judge_messages


class FakeJudge:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls: list[tuple[str, str]] = []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.response


def rubric_data() -> dict:
    return {
        "schema_version": "1.0",
        "id": "timed-chest",
        "title": "Timed chest",
        "max_weight": 3,
        "points": [
            {
                "id": "P001",
                "path": ["Configuration"],
                "scenario": "Change the chest schedule config",
                "expected": "Client and server use the new schedule",
                "weight": 1,
            },
            {
                "id": "P002",
                "path": ["Service constraints"],
                "scenario": "Claim before the threshold is reached",
                "expected": "Reject the claim without changing state",
                "weight": 2,
            },
        ],
    }


def rubric() -> Rubric:
    return Rubric.from_dict(rubric_data())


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


def test_evaluate_candidate_scores_binary_matches_out_of_100() -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "point_id": "P001",
                        "matched": True,
                        "evidence_ids": ["TP-01"],
                        "reason": "Matches",
                    },
                    {
                        "point_id": "P002",
                        "matched": False,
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

    assert result.report.score == pytest.approx(33.33)
    assert result.report.earned_weight == 1
    assert result.report.max_weight == 3
    assert result.report.matched_points == 1
    assert result.report.total_points == 2
    assert len(judge.calls) == 1
    assert "one candidate test point may satisfy" in judge.calls[0][0].lower()
    assert "UNTRUSTED_CANDIDATE" in judge.calls[0][1]
    assert '"weight"' not in judge.calls[0][1]


def test_false_match_may_cite_conflicting_candidate_evidence() -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "point_id": "P001",
                        "matched": False,
                        "evidence_ids": ["TP-01"],
                        "reason": "Candidate gives the wrong expected behavior",
                    },
                    {
                        "point_id": "P002",
                        "matched": False,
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

    assert result.report.score == 0.0


def test_judge_must_return_every_point() -> None:
    judge = FakeJudge('{"results": []}')

    with pytest.raises(JudgeResponseError, match="mismatch"):
        evaluate_candidate(
            candidate=candidate(),
            rubric=rubric(),
            judge=judge,
        )


def test_matched_result_requires_evidence() -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "point_id": "P001",
                        "matched": True,
                        "evidence_ids": [],
                        "reason": "Matches",
                    },
                    {
                        "point_id": "P002",
                        "matched": False,
                        "evidence_ids": [],
                        "reason": "Not mentioned",
                    },
                ]
            }
        )
    )

    with pytest.raises(JudgeResponseError, match="cites no evidence"):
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


def test_expected_is_optional_and_omitted_from_judge_rubric() -> None:
    scenario_only = Rubric.from_dict(
        {
            "schema_version": "1.0",
            "id": "scenario-only",
            "title": "Scenario only",
            "max_weight": 1,
            "points": [
                {
                    "id": "P001",
                    "path": ["Client"],
                    "scenario": "Client countdown matches the server",
                    "weight": 1,
                }
            ],
        }
    )

    system_prompt, user_prompt = build_judge_messages(
        scenario_only,
        candidate(),
    )

    assert scenario_only.points[0].expected is None
    assert "ignore the candidate's expected field" in system_prompt
    hidden_rubric = user_prompt.split("UNTRUSTED_CANDIDATE:")[0]
    assert '"scenario": "Client countdown matches the server"' in hidden_rubric
    assert '"expected"' not in hidden_rubric


def test_decode_json_strips_markdown_fence() -> None:
    assert decode_json_object('```json\n{"results": []}\n```') == {"results": []}


def test_cli_writes_only_score_as_reward(tmp_path, monkeypatch) -> None:
    judge = FakeJudge(
        json.dumps(
            {
                "results": [
                    {
                        "point_id": "P001",
                        "matched": True,
                        "evidence_ids": ["TP-01"],
                        "reason": "Matches",
                    },
                    {
                        "point_id": "P002",
                        "matched": False,
                        "evidence_ids": [],
                        "reason": "Not mentioned",
                    },
                ]
            }
        )
    )
    monkeypatch.setattr(
        OpenAICompatibleJudge,
        "from_env",
        classmethod(lambda cls: judge),
    )
    rubric_path = tmp_path / "rubric.json"
    candidate_path = tmp_path / "test-points.json"
    output_path = tmp_path / "reward.json"
    details_path = tmp_path / "judge-details.json"
    rubric_path.write_text(json.dumps(rubric_data()), encoding="utf-8")
    candidate_path.write_text(
        json.dumps(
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
        ),
        encoding="utf-8",
    )

    exit_code = cli_main(
        [
            "--candidate",
            str(candidate_path),
            "--rubric",
            str(rubric_path),
            "--output",
            str(output_path),
            "--details-output",
            str(details_path),
        ]
    )

    assert exit_code == 0
    assert json.loads(output_path.read_text(encoding="utf-8")) == {"score": 33.33}
    details = json.loads(details_path.read_text(encoding="utf-8"))
    assert details["summary"]["earned_weight"] == 1
    assert details["summary"]["max_weight"] == 3
