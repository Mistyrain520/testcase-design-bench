"""CLI used by a task's tests/test.sh during verification."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .engine import evaluate_candidate
from .judge import OpenAICompatibleJudge
from .models import (
    CandidateDocument,
    CandidateInputError,
    JudgeInfrastructureError,
    JudgeResponseError,
    Rubric,
    RubricError,
)
from .scoring import zero_report


def _load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--rubric", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--details-output", type=Path)
    args = parser.parse_args(argv)

    try:
        rubric = Rubric.from_dict(_load_json(args.rubric))
    except (OSError, json.JSONDecodeError, RubricError) as exc:
        print(f"Rubric error: {exc}", file=sys.stderr)
        return 2

    details: dict[str, object]
    try:
        candidate = CandidateDocument.from_dict(_load_json(args.candidate))
    except (OSError, json.JSONDecodeError, CandidateInputError) as exc:
        report = zero_report(rubric, reason=f"Candidate input error: {exc}")
        _write_json(args.output, report.scores)
        details = {
            "status": "candidate_error",
            "error": str(exc),
            "results": [
                {
                    "checkpoint_id": result.checkpoint_id,
                    "status": result.status.value,
                    "evidence_ids": [],
                    "reason": result.reason,
                }
                for result in report.results
            ],
            "scores": report.scores,
        }
        if args.details_output:
            _write_json(args.details_output, details)
        return 0

    try:
        evaluation = evaluate_candidate(
            candidate=candidate,
            rubric=rubric,
            judge=OpenAICompatibleJudge.from_env(),
        )
    except (ValueError, JudgeInfrastructureError, JudgeResponseError) as exc:
        print(f"Judge infrastructure error: {exc}", file=sys.stderr)
        return 2

    _write_json(args.output, evaluation.report.scores)
    details = {
        "status": "evaluated",
        "judge_response": evaluation.raw_judge_response,
        "results": [
            {
                "checkpoint_id": result.checkpoint_id,
                "status": result.status.value,
                "evidence_ids": list(result.evidence_ids),
                "reason": result.reason,
            }
            for result in evaluation.report.results
        ],
        "scores": evaluation.report.scores,
    }
    if args.details_output:
        _write_json(args.details_output, details)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
