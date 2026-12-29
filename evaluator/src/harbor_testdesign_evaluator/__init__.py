"""Semantic test-point evaluation with deterministic numeric scoring."""

from .engine import evaluate_candidate
from .judge import JudgeClient, OpenAICompatibleJudge
from .models import (
    CandidateDocument,
    CandidatePoint,
    CheckpointStatus,
    JudgeCheckpointResult,
    Rubric,
    RubricPoint,
    ScoreReport,
)
from .scoring import score_results

__all__ = [
    "CandidateDocument",
    "CandidatePoint",
    "CheckpointStatus",
    "JudgeCheckpointResult",
    "JudgeClient",
    "OpenAICompatibleJudge",
    "Rubric",
    "RubricPoint",
    "ScoreReport",
    "evaluate_candidate",
    "score_results",
]
