from __future__ import annotations

from harbor_testdesign_evaluator.rubric_mmd import parse_rubric_mmd

from testcase_design_bench.rubric_cli import normalize_rubric_source


def test_normalizes_raw_xmind_outline_with_multiple_top_level_branches() -> None:
    source = """\
配表控制
\t修改配表时间=>导表后验证修改生效（5）
宝箱领取前
\t倒计时正确（1）
"""

    parse_text, mermaid_text = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert mermaid_text.startswith("%% rubric-id: tcd-game-001\n")
    assert "  root((tcd-game-001))" in mermaid_text
    assert rubric.title == "tcd-game-001"
    assert rubric.max_weight == 6
    assert [point.path for point in rubric.points] == [
        ("配表控制",),
        ("宝箱领取前",),
    ]


def test_normalizes_raw_xmind_outline_with_explicit_root() -> None:
    source = """\
定时在线宝箱
\t配表控制
\t\t修改配表时间=>导表后验证修改生效(5)
"""

    parse_text, _ = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert rubric.title == "定时在线宝箱"
    assert rubric.points[0].path == ("配表控制",)
    assert rubric.points[0].weight == 5


def test_leaves_complete_mermaid_document_unchanged() -> None:
    source = """\
%% rubric-id: complete

mindmap
  root((Complete))
    Group
      Scenario => Expected(1)
"""

    parse_text, mermaid_text = normalize_rubric_source(source, "ignored-task")

    assert parse_text == source
    assert mermaid_text == source


def test_normalizes_markdown_bullet_outline() -> None:
    source = """\
- 配表控制
  - 修改配表时间 => 导表后验证修改生效（5）
- 宝箱领取前
  - 倒计时正确(1)
"""

    parse_text, _ = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert rubric.max_weight == 6
    assert rubric.points[0].path == ("配表控制",)
    assert rubric.points[0].scenario == "修改配表时间"
    assert rubric.points[1].scenario == "倒计时正确"
    assert rubric.points[1].expected is None


def test_normalizes_markdown_headings_and_child_bullets() -> None:
    source = """\
# 定时在线宝箱
## 配表控制
- 修改配表时间 => 导表后验证修改生效(5)
## 宝箱领取前
- 倒计时正确（1）
"""

    parse_text, _ = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert rubric.title == "定时在线宝箱"
    assert [point.path for point in rubric.points] == [
        ("配表控制",),
        ("宝箱领取前",),
    ]
    assert rubric.max_weight == 6


def test_normalizes_numbered_unicode_and_checkbox_lists() -> None:
    source = """\
1. 配表控制
   1) 修改配表时间 => 导表后验证修改生效(5)
• 宝箱领取前
\t- [ ] 倒计时正确（1）
"""

    parse_text, _ = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert [point.path for point in rubric.points] == [
        ("配表控制",),
        ("宝箱领取前",),
    ]
    assert rubric.max_weight == 6


def test_strips_outer_markdown_code_fence() -> None:
    source = """\
```mermaid
mindmap
  root((Fenced))
    Group
      Scenario => Expected(1)
```
"""

    parse_text, mermaid_text = normalize_rubric_source(source, "ignored")
    rubric = parse_rubric_mmd(parse_text)

    assert mermaid_text.startswith("%% rubric-id: ignored\n\nmindmap\n")
    assert rubric.title == "Fenced"
    assert rubric.points[0].scenario == "Scenario"


def test_does_not_strip_negative_number_from_scenario() -> None:
    source = """\
边界值
\t-1 不属于有效范围 => 应被拒绝(1)
其他边界
\t正常值 => 应被接受(1)
"""

    parse_text, _ = normalize_rubric_source(source, "tcd-game-001")
    rubric = parse_rubric_mmd(parse_text)

    assert rubric.points[0].scenario == "-1 不属于有效范围"
