"""Compatibility wrapper for ``uv run compile-rubric``."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "evaluator" / "src"))

from testcase_design_bench.rubric_cli import main

if __name__ == "__main__":
    raise SystemExit(main())
