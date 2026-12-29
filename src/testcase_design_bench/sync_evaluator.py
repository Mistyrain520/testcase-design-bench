"""Copy the shared evaluator package into every task's verifier directory."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "evaluator" / "src" / "harbor_testdesign_evaluator"
DATASET_DIR = REPO_ROOT / "dataset"


def discover_task_tests(dataset_dir: Path) -> list[Path]:
    """Return verifier directories for tasks in a Harbor dataset directory."""
    if not dataset_dir.is_dir():
        raise SystemExit(f"Dataset directory does not exist: {dataset_dir}")

    tests_dirs = sorted(
        tests_dir
        for tests_dir in dataset_dir.glob("*/tests")
        if tests_dir.is_dir() and (tests_dir / "test.sh").is_file()
    )
    if not tests_dirs:
        raise SystemExit(f"No task verifier directories found in: {dataset_dir}")
    return tests_dirs


def sync_evaluator(tests_dir: Path) -> Path:
    """Replace one task's vendored evaluator with the canonical source."""
    target = tests_dir / "vendor" / "harbor_testdesign_evaluator"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(
        SOURCE,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    return target


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync the evaluator into every task verifier directory."
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DATASET_DIR,
        help="Harbor dataset directory to scan (default: repository dataset/).",
    )
    args = parser.parse_args()

    dataset_dir = args.dataset_dir.resolve()
    for tests_dir in discover_task_tests(dataset_dir):
        target = sync_evaluator(tests_dir)
        print(f"Synced {SOURCE} -> {target}")
    return 0
