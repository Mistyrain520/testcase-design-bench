"""Compile task rubric Mermaid sources into runtime JSON."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from harbor_testdesign_evaluator.models import RubricError
from harbor_testdesign_evaluator.rubric_mmd import parse_rubric_mmd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = REPO_ROOT / "dataset"
_RUBRIC_ID_RE = re.compile(r"^%%\s*rubric-id\s*:", re.MULTILINE)
_HEADING_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<marks>#{1,6})[ \t]+(?P<text>.+?)\s*$"
)
_LIST_ITEM_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:[-*+•·▪◦]|\d+[.)])[ \t]+(?P<text>.+?)\s*$"
)
_CHECKBOX_RE = re.compile(r"^\[[ xX]\][ \t]+(?P<text>.+?)\s*$")


def discover_rubric_sources(
    dataset_dir: Path,
    task_name: str | None,
) -> tuple[list[Path], list[str]]:
    """Find rubric MMD files for one task or all tasks in a dataset."""
    if not dataset_dir.is_dir():
        raise SystemExit(f"Dataset directory does not exist: {dataset_dir}")

    if task_name is not None:
        normalized = task_name.strip().rstrip("/\\").replace("\\", "/")
        task_slug = normalized.rsplit("/", maxsplit=1)[-1]
        if not task_slug:
            raise SystemExit("Task name must not be empty")
        task_dir = dataset_dir / task_slug
        if not task_dir.is_dir():
            raise SystemExit(f"Task directory does not exist: {task_dir}")
        task_dirs = [task_dir]
    else:
        task_dirs = sorted(
            task_toml.parent for task_toml in dataset_dir.glob("*/task.toml")
        )

    sources: list[Path] = []
    skipped: list[str] = []
    for task_dir in task_dirs:
        source = task_dir / "tests" / "rubric.mmd"
        if source.is_file():
            sources.append(source)
        else:
            skipped.append(task_dir.name)
    return sources, skipped


def _indent_width(line: str) -> tuple[int, str]:
    content = line.lstrip(" \t")
    leading = line[: len(line) - len(content)]
    indent = sum(4 if char == "\t" else 1 for char in leading)
    return indent, content.strip()


def _strip_code_fence(lines: list[str]) -> list[str]:
    meaningful = [index for index, line in enumerate(lines) if line.strip()]
    if not meaningful:
        return lines
    first = meaningful[0]
    last = meaningful[-1]
    if lines[first].strip().startswith("```") and lines[last].strip() == "```":
        return [*lines[:first], *lines[first + 1 : last], *lines[last + 1 :]]
    return lines


def _normalize_pasted_markup(lines: list[str]) -> list[str]:
    """Convert common Markdown/XMind clipboard representations to an outline."""
    normalized: list[str] = []
    heading_level = 0

    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("%%"):
            normalized.append(raw_line)
            continue

        heading = _HEADING_RE.match(raw_line)
        if heading:
            heading_level = len(heading.group("marks"))
            base_indent = sum(
                4 if char == "\t" else 1 for char in heading.group("indent")
            )
            width = base_indent + (heading_level - 1) * 4
            normalized.append(f"{' ' * width}{heading.group('text').strip()}")
            continue

        list_item = _LIST_ITEM_RE.match(raw_line)
        if list_item:
            indent_text = list_item.group("indent")
            content = list_item.group("text").strip()
        else:
            indent_text = raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]
            content = stripped

        checkbox = _CHECKBOX_RE.match(content)
        if checkbox:
            content = checkbox.group("text").strip()

        base_indent = heading_level * 4
        local_indent = sum(4 if char == "\t" else 1 for char in indent_text)
        normalized.append(f"{' ' * (base_indent + local_indent)}{content}")

    return normalized


def normalize_rubric_source(text: str, task_slug: str) -> tuple[str, str]:
    """Return parse-ready Mermaid and the Mermaid text used for syntax checks."""
    lines = _strip_code_fence(text.lstrip("\ufeff").splitlines())
    meaningful = [
        (line_no, *_indent_width(line))
        for line_no, line in enumerate(lines, start=1)
        if line.strip() and not line.strip().startswith("%%")
    ]
    if not meaningful:
        return text, text
    if meaningful[0][2] == "mindmap":
        fenced_free = "\n".join(lines) + "\n"
        if not any(
            _RUBRIC_ID_RE.match(line.strip())
            for line in lines
            if line.strip().startswith("%%")
        ):
            fenced_free = f"%% rubric-id: {task_slug}\n\n{fenced_free}"
        return fenced_free, fenced_free

    lines = _normalize_pasted_markup(lines)
    meaningful = [
        (line_no, *_indent_width(line))
        for line_no, line in enumerate(lines, start=1)
        if line.strip() and not line.strip().startswith("%%")
    ]

    comments = [line.strip() for line in lines if line.strip().startswith("%%")]
    if not any(_RUBRIC_ID_RE.match(comment) for comment in comments):
        comments.insert(0, f"%% rubric-id: {task_slug}")

    node_lines = meaningful
    top_indent = min(indent for _, indent, _ in node_lines)
    top_level = [node for node in node_lines if node[1] == top_indent]
    indent_levels = {
        width: level
        for level, width in enumerate(sorted({indent for _, indent, _ in node_lines}))
    }

    normalized_nodes: list[str] = []
    has_explicit_root = len(top_level) == 1
    if has_explicit_root:
        root_line_no, _, root_title = top_level[0]
        normalized_nodes.append(f"  root(({root_title}))")
    else:
        root_line_no = -1
        normalized_nodes.append(f"  root(({task_slug}))")

    for line_no, indent, content in node_lines:
        if line_no == root_line_no:
            continue
        level = indent_levels[indent]
        spaces = (2 if has_explicit_root else 4) + level * 2
        normalized_nodes.append(f"{' ' * spaces}{content}")

    normalized = "\n".join([*comments, "", "mindmap", *normalized_nodes]) + "\n"
    return normalized, normalized


def _check_mermaid_syntax(mermaid_text: str, source: Path) -> bool:
    checker = REPO_ROOT / "scripts" / "check_mermaid_syntax.mjs"
    try:
        result = subprocess.run(
            ["node", str(checker), "--stdin", str(source.resolve())],
            input=mermaid_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError as exc:
        print(f"Mermaid syntax checker could not start: {exc}", file=sys.stderr)
        return False
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip()
        print(message or "Mermaid syntax check failed", file=sys.stderr)
        return False
    return True


def _render_rubric(source: Path) -> str | None:
    try:
        source_text = source.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Rubric compilation failed for {source}: {exc}", file=sys.stderr)
        return None

    task_slug = source.parents[1].name
    parse_text, mermaid_text = normalize_rubric_source(source_text, task_slug)

    if not _check_mermaid_syntax(mermaid_text, source):
        return None

    try:
        rubric = parse_rubric_mmd(parse_text)
    except RubricError as exc:
        print(f"Rubric compilation failed for {source}: {exc}", file=sys.stderr)
        return None

    point_data: list[dict[str, object]] = []
    for point in rubric.points:
        compiled_point: dict[str, object] = {
            "id": point.id,
            "path": list(point.path),
            "scenario": point.scenario,
        }
        if point.expected is not None:
            compiled_point["expected"] = point.expected
        compiled_point["weight"] = point.weight
        point_data.append(compiled_point)

    runtime = {
        "schema_version": rubric.schema_version,
        "id": rubric.rubric_id,
        "title": rubric.title,
        "max_weight": rubric.max_weight,
        "points": point_data,
    }
    return json.dumps(runtime, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Compile dataset/<task>/tests/rubric.mmd to rubric.json. "
            "Without a task, compile every task that has a rubric.mmd."
        )
    )
    parser.add_argument(
        "task",
        nargs="?",
        help="Task directory name or full name, e.g. tcd-game-001.",
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DATASET_DIR,
        help="Harbor dataset directory to scan (default: repository dataset/).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail if an output file is missing or differs from compiled JSON.",
    )
    args = parser.parse_args()

    sources, skipped = discover_rubric_sources(
        args.dataset_dir.resolve(),
        args.task,
    )
    if not sources:
        if args.task is not None:
            print(f"Skipped {args.task}: tests/rubric.mmd not found")
        return 0

    prepared: list[tuple[Path, Path, str]] = []
    for source in sources:
        rendered = _render_rubric(source)
        if rendered is None:
            return 1
        prepared.append((source, source.with_name("rubric.json"), rendered))

    if args.check:
        failed = False
        for source, output, rendered in prepared:
            try:
                current = output.read_text(encoding="utf-8")
            except OSError as exc:
                print(
                    f"Rubric drift check failed for {source}: {exc}",
                    file=sys.stderr,
                )
                failed = True
                continue
            if current != rendered:
                print(
                    f"Rubric drift check failed: {output} is out of date",
                    file=sys.stderr,
                )
                failed = True
        return 1 if failed else 0

    for source, output, rendered in prepared:
        output.write_text(rendered, encoding="utf-8")
        print(f"Compiled {source} -> {output}")
    for task_slug in skipped:
        print(f"Skipped {task_slug}: tests/rubric.mmd not found")
    return 0
