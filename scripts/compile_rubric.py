"""Validate a human-edited YAML rubric source and write runtime JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "evaluator" / "src"))

from harbor_testdesign_evaluator.models import Rubric, RubricError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    try:
        raw = yaml.safe_load(args.source.read_text(encoding="utf-8"))
        rubric = Rubric.from_dict(raw)
    except (OSError, yaml.YAMLError, RubricError) as exc:
        print(f"Rubric compilation failed: {exc}", file=sys.stderr)
        return 1

    runtime = {
        "schema_version": rubric.schema_version,
        "id": rubric.rubric_id,
        "title": rubric.title,
        "points": [
            {
                "id": point.id,
                "title": point.title,
                "description": point.description,
                "weight": point.weight,
                "critical": point.critical,
            }
            for point in rubric.points
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(runtime, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
