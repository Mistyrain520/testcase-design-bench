from __future__ import annotations

import pytest
from harbor_testdesign_evaluator.models import RubricError
from harbor_testdesign_evaluator.rubric_mmd import parse_rubric_mmd


def test_parse_rubric_mmd_supports_nested_categories() -> None:
    rubric = parse_rubric_mmd(
        """\
%% rubric-id: nested-chest

mindmap
  root((Nested chest))
    Service constraints
      Duplicate requests
        Player retries the same claim => only one reward is granted(2)
      Weak network
        Player retries after a timeout（1）
    Daily reset
      Reset boundary => progress and claim states are cleared(3)
"""
    )

    assert rubric.rubric_id == "nested-chest"
    assert rubric.title == "Nested chest"
    assert rubric.max_weight == 6
    assert [point.id for point in rubric.points] == ["P001", "P002", "P003"]
    assert rubric.points[0].path == ("Service constraints", "Duplicate requests")
    assert rubric.points[0].scenario == "Player retries the same claim"
    assert rubric.points[0].expected == "only one reward is granted"
    assert rubric.points[0].weight == 2
    assert rubric.points[1].scenario == "Player retries after a timeout"
    assert rubric.points[1].expected is None
    assert rubric.points[2].path == ("Daily reset",)


def test_parse_rubric_mmd_ignores_terminal_notes_without_weight() -> None:
    rubric = parse_rubric_mmd(
        """\
%% rubric-id: invalid
mindmap
  root((Invalid))
    Group
      Scenario with a score(1)
      Item overflow belongs to the backpack system and is not scored here.
"""
    )

    assert rubric.max_weight == 1
    assert len(rubric.points) == 1
    assert rubric.points[0].scenario == "Scenario with a score"


def test_parse_rubric_mmd_ignores_note_directly_under_root() -> None:
    rubric = parse_rubric_mmd(
        """\
%% rubric-id: root-note
mindmap
  root((Root))
    Group
      Scenario with a score(1)
    Out of scope for this version
"""
    )

    assert rubric.max_weight == 1
    assert len(rubric.points) == 1
    assert rubric.points[0].path == ("Group",)


def test_parse_rubric_mmd_rejects_expected_without_weight() -> None:
    with pytest.raises(RubricError, match="scenario => expected"):
        parse_rubric_mmd(
            """\
%% rubric-id: invalid
mindmap
  root((Invalid))
    Group
      Scenario => expected but no weight
"""
        )


def test_parse_rubric_mmd_rejects_non_positive_weight() -> None:
    with pytest.raises(RubricError, match="positive integer"):
        parse_rubric_mmd(
            """\
%% rubric-id: invalid
mindmap
  root((Invalid))
    Group
      Scenario with an invalid weight(0)
"""
        )


def test_parse_rubric_mmd_rejects_inconsistent_sibling_indentation() -> None:
    with pytest.raises(RubricError, match="siblings"):
        parse_rubric_mmd(
            """\
%% rubric-id: invalid
mindmap
  root((Invalid))
    Group
      First scenario => first expected(1)
     Second scenario => second expected(1)
"""
        )


def test_parse_rubric_mmd_rejects_scored_category() -> None:
    with pytest.raises(RubricError, match="category nodes"):
        parse_rubric_mmd(
            """\
%% rubric-id: invalid
mindmap
  root((Invalid))
    Category(1)
      Scenario => expected(1)
"""
        )
