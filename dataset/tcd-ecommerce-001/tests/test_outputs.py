"""Baseline structural checks for the e-commerce test-design artifact.

These checks validate format, traceability and coverage categories. They do not
yet measure the semantic quality of individual test cases.
"""

import json
import os
from pathlib import Path
from typing import Any

import pytest

OUTPUT_PATH = Path(os.environ.get("TEST_CASES_PATH", "/app/output/test-cases.json"))
MIN_CASES = 12
EXPECTED_REQUIREMENTS = {f"REQ-ECOM-{index:03d}" for index in range(1, 10)}
REQUIRED_TYPES = {
    "functional",
    "boundary",
    "negative",
    "state",
    "security",
    "concurrency",
    "recovery",
    "compatibility",
}
ALLOWED_TYPES = REQUIRED_TYPES | {"performance"}
ALLOWED_PRIORITIES = {"P0", "P1", "P2"}


@pytest.fixture(scope="module")
def document() -> dict[str, Any]:
    assert OUTPUT_PATH.is_file(), f"Missing deliverable: {OUTPUT_PATH}"
    return json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def cases(document: dict[str, Any]) -> list[dict[str, Any]]:
    value = document.get("cases")
    assert isinstance(value, list), "'cases' must be an array"
    return value


def test_document_schema(document: dict[str, Any]) -> None:
    assert document.get("schema_version") == "1.0"
    assert isinstance(document.get("title"), str) and document["title"].strip()


def test_minimum_case_count(cases: list[dict[str, Any]]) -> None:
    assert len(cases) >= MIN_CASES, f"Expected at least {MIN_CASES} cases"


def test_case_fields_and_unique_ids(cases: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    for case in cases:
        case_id = case.get("id")
        assert isinstance(case_id, str) and case_id.startswith("TC-ECOM-")
        assert case_id not in seen, f"Duplicate case id: {case_id}"
        seen.add(case_id)

        assert isinstance(case.get("title"), str) and case["title"].strip()
        assert case.get("type") in ALLOWED_TYPES
        assert case.get("priority") in ALLOWED_PRIORITIES
        assert isinstance(case.get("expected_result"), str)
        assert case["expected_result"].strip()
        assert isinstance(case.get("preconditions"), list)


def test_steps_are_executable(cases: list[dict[str, Any]]) -> None:
    for case in cases:
        steps = case.get("steps")
        assert isinstance(steps, list) and steps, f"{case.get('id')} has no steps"
        for step in steps:
            assert isinstance(step, dict)
            assert isinstance(step.get("action"), str) and step["action"].strip()
            assert isinstance(step.get("expected"), str) and step["expected"].strip()


def test_requirement_traceability(cases: list[dict[str, Any]]) -> None:
    referenced: set[str] = set()
    for case in cases:
        requirements = case.get("requirement_ids")
        assert isinstance(requirements, list) and requirements
        assert set(requirements) <= EXPECTED_REQUIREMENTS
        referenced.update(requirements)
    assert referenced == EXPECTED_REQUIREMENTS, (
        f"Missing requirements: {sorted(EXPECTED_REQUIREMENTS - referenced)}"
    )


def test_required_coverage_categories(cases: list[dict[str, Any]]) -> None:
    present = {case.get("type") for case in cases}
    missing = REQUIRED_TYPES - present
    assert not missing, f"Missing case types: {sorted(missing)}"
