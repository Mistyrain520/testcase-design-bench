"""Strict conversion of the human-edited Mermaid rubric into runtime data."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import Rubric, RubricError, RubricPoint

_RUBRIC_ID_RE = re.compile(r"^%%\s*rubric-id\s*:\s*(?P<value>.+?)\s*$")
_ROOT_RE = re.compile(r"^root\(\((?P<value>.+)\)\)$")
_LEAF_RE = re.compile(
    r"^(?P<scenario>.+?)\s*=>\s*(?P<expected>.+?)"
    r"[（(](?P<weight>[1-9]\d*)[）)]$"
)
_SCENARIO_ONLY_RE = re.compile(
    r"^(?P<scenario>.+?)[（(](?P<weight>[1-9]\d*)[）)]$"
)
_TRAILING_WEIGHT_RE = re.compile(r"[（(][1-9]\d*[）)]$")
_NON_POSITIVE_WEIGHT_RE = re.compile(r"[（(](?P<weight>[+-]?\d+)[）)]$")


@dataclass
class _TreeNode:
    label: str
    line_no: int
    children: list[_TreeNode] = field(default_factory=list)
    child_indent: int | None = None


@dataclass(frozen=True)
class _Leaf:
    scenario: str
    expected: str | None
    weight: int


def parse_rubric_mmd(text: str) -> Rubric:
    """Parse the supported MMD subset into a validated runtime rubric."""
    rubric_id: str | None = None
    seen_mindmap = False
    node_lines: list[tuple[int, str]] = []

    for line_no, raw_line in enumerate(text.lstrip("\ufeff").splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("%%"):
            metadata = _RUBRIC_ID_RE.match(stripped)
            if metadata:
                rubric_id = metadata.group("value").strip()
            continue
        if not seen_mindmap:
            if stripped != "mindmap":
                raise RubricError(
                    f"Line {line_no}: expected 'mindmap' before rubric nodes"
                )
            seen_mindmap = True
            continue
        node_lines.append((line_no, raw_line))

    if not seen_mindmap:
        raise RubricError("Missing 'mindmap' declaration")
    if not rubric_id:
        raise RubricError("Missing '%% rubric-id: <id>' metadata")
    if not node_lines:
        raise RubricError("The mindmap has no nodes")

    root_line_no, root_raw = node_lines[0]
    root_indent, root_content = _split_indentation(root_raw)
    root_match = _ROOT_RE.fullmatch(root_content)
    if not root_match:
        raise RubricError(f"Line {root_line_no}: root must use 'root((title))' syntax")
    title = root_match.group("value").strip()
    if not title:
        raise RubricError(f"Line {root_line_no}: rubric title must not be empty")
    root = _TreeNode(label=title, line_no=root_line_no)
    stack: list[tuple[int, _TreeNode]] = [(root_indent, root)]

    for line_no, raw_line in node_lines[1:]:
        indent, label = _split_indentation(raw_line)
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise RubricError(f"Line {line_no}: node is not nested under the root")
        parent = stack[-1][1]
        if parent.child_indent is None:
            parent.child_indent = indent
        elif parent.child_indent != indent:
            raise RubricError(
                f"Line {line_no}: siblings under {parent.label!r} must use "
                f"{parent.child_indent} columns of indentation"
            )
        node = _TreeNode(label=label, line_no=line_no)
        parent.children.append(node)
        stack.append((indent, node))

    points: list[RubricPoint] = []
    seen_criteria: dict[tuple[str, str | None], int] = {}
    for child in root.children:
        _collect_points(child, path=(), points=points, seen_criteria=seen_criteria)
    if not points:
        raise RubricError("The mindmap has no scoring leaves")

    return Rubric(
        schema_version="1.0",
        rubric_id=rubric_id,
        title=title,
        max_weight=sum(point.weight for point in points),
        points=tuple(points),
    )


def _collect_points(
    node: _TreeNode,
    *,
    path: tuple[str, ...],
    points: list[RubricPoint],
    seen_criteria: dict[tuple[str, str | None], int],
) -> None:
    if node.children:
        if "=>" in node.label or _TRAILING_WEIGHT_RE.search(node.label):
            raise RubricError(
                f"Line {node.line_no}: category nodes must not contain a "
                "scenario/expected separator or trailing weight"
            )
        child_path = path + (node.label,)
        for child in node.children:
            _collect_points(
                child,
                path=child_path,
                points=points,
                seen_criteria=seen_criteria,
            )
        return

    if not path:
        raise RubricError(
            f"Line {node.line_no}: scoring leaves must be nested under a category"
        )
    leaf = _parse_leaf(node.label, line_no=node.line_no)
    if leaf is None:
        return
    criterion = (leaf.scenario, leaf.expected)
    if criterion in seen_criteria:
        raise RubricError(
            f"Line {node.line_no}: duplicate scoring criterion "
            f"(first declared on line {seen_criteria[criterion]})"
        )
    seen_criteria[criterion] = node.line_no
    points.append(
        RubricPoint(
            id=f"P{len(points) + 1:03d}",
            path=path,
            scenario=leaf.scenario,
            expected=leaf.expected,
            weight=leaf.weight,
        )
    )


def _parse_leaf(label: str, *, line_no: int) -> _Leaf | None:
    separator_count = label.count("=>")
    if separator_count > 1:
        raise RubricError(
            f"Line {line_no}: scoring leaf must contain at most one '=>' "
            "between scenario and optional expected"
        )
    if separator_count == 1:
        match = _LEAF_RE.fullmatch(label)
        if not match:
            raise RubricError(
                f"Line {line_no}: scoring leaf must use "
                "'scenario => expected(positive-integer-weight)'"
            )
        scenario = match.group("scenario").strip()
        expected = match.group("expected").strip()
        if not scenario or not expected:
            raise RubricError(
                f"Line {line_no}: scoring leaf scenario and expected must not be empty"
            )
        return _Leaf(
            scenario=scenario,
            expected=expected,
            weight=int(match.group("weight")),
        )

    match = _SCENARIO_ONLY_RE.fullmatch(label)
    if match:
        scenario = match.group("scenario").strip()
        if not scenario:
            raise RubricError(
                f"Line {line_no}: scoring leaf scenario must not be empty"
            )
        return _Leaf(
            scenario=scenario,
            expected=None,
            weight=int(match.group("weight")),
        )

    invalid_weight = _NON_POSITIVE_WEIGHT_RE.search(label)
    if invalid_weight:
        raise RubricError(
            f"Line {line_no}: scoring leaf weight must be a positive integer"
        )

    # A terminal node without a scoring weight is visible documentation only.
    return None


def _split_indentation(raw_line: str) -> tuple[int, str]:
    content = raw_line.lstrip(" \t")
    leading = raw_line[: len(raw_line) - len(content)]
    indent = sum(4 if char == "\t" else 1 for char in leading)
    return indent, content.strip()
