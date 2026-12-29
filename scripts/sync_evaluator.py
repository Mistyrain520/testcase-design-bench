"""Copy the shared evaluator package into a task's verifier directory."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "evaluator" / "src" / "harbor_testdesign_evaluator"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_tests_dir", type=Path)
    args = parser.parse_args()

    tests_dir = args.task_tests_dir.resolve()
    if not (tests_dir / "test.sh").is_file():
        raise SystemExit(f"Not a task verifier directory: {tests_dir}")
    target = tests_dir / "vendor" / "harbor_testdesign_evaluator"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(
        SOURCE,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
