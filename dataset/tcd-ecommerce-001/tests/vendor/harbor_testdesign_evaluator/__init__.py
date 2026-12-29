"""Semantic test-point evaluation with deterministic numeric scoring."""

from .engine import evaluate_candidate
from .judge import JudgeClient, OpenAICompatibleJudge
from .models import (
    CandidateDocument,
    CandidatePoint,
    JudgePointResult,
    Rubric,
    RubricPoint,
    ScoreReport,
)
from .rubric_mmd import parse_rubric_mmd
from .scoring import score_results

__all__ = [
    "CandidateDocument",
    "CandidatePoint",
    "JudgeClient",
    "JudgePointResult",
    "OpenAICompatibleJudge",
    "Rubric",
    "RubricPoint",
    "ScoreReport",
    "evaluate_candidate",
    "parse_rubric_mmd",
    "score_results",
]
