---
name: test-case-design
description: Design effective, risk-driven software test coverage from requirements and incomplete specifications. Use when asked to analyze requirements, identify missing edge cases, or create test points and test cases for a feature.
---

# Test Case Design

Use this workflow to turn a product requirement into high-value test coverage.
Treat the requirement as product intent, not as an exhaustive test checklist.

## Analyze the product model

Identify:

- Actors, entities, configuration, and external dependencies.
- States, transitions, actions, rewards, persistence, and reset boundaries.
- Rules that must remain true across actions, sessions, processes, and dates.
- Places where client state can disagree with authoritative server state.
- Requirement gaps that create meaningful product, data, consistency, or recovery
  risks.

Do not invent unrelated product scope. Expand only risks that arise naturally
from the described system, its lifecycle, or its operational environment.

## Cover complementary risk dimensions

Use the dimensions below as a reasoning checklist, not as a required output
taxonomy:

- **Configuration and data:** default and custom values, add/remove/reload,
  invalid or missing configuration, empty and extreme quantities.
- **Boundaries:** below, exactly at, and above a limit; first, last, zero, and
  maximum values; rounding and aggregation.
- **State transitions:** initial, intermediate, completed, repeated, cancelled,
  reordered, and partially completed actions.
- **Time and lifecycle:** online/offline, logout/disconnect, refresh/reconnect,
  device changes, process or server restart, daily reset, timezone, and local
  clock manipulation.
- **Concurrency and reliability:** rapid repeated actions, multiple clients,
  retries, duplicate delivery, lost or delayed responses, reordered events, and
  atomic state/reward updates.
- **Authority and consistency:** server-authoritative decisions, stale clients,
  forged requests, reward/state consistency, and visible client feedback.
- **User-visible outcomes:** correct state, countdown, reward, message, and
  display behavior for the relevant data range.

Stop expanding a dimension when its scenarios no longer produce a distinct,
observable risk for the feature being designed.

## Convert risks into testable checks

For each distinct risk:

1. Define a concrete trigger or condition.
2. Define the correct, observable result.
3. Keep the point focused on one independently evaluable behavior.
4. Use domain-specific behavior instead of vague wording such as "works
   normally", "no exception", or "is correct".
5. Prefer outcomes over implementation details unless the requirement explicitly
   mandates an implementation.
6. Remove duplicates while retaining distinct failure modes.

It is valid to infer important edge cases that the requirement omits. A strong
test point explains a realistic way the feature could fail and the expected
behavior that prevents that failure.

## Adapt to the requested deliverable

This skill defines how to reason about test coverage, not the output format. The
user or task instruction defines the deliverable and must be followed exactly.

- For a test-point list, express each result as a concise scenario and expected
  outcome.
- For full test cases, add the requested preconditions, steps, test data, and
  expected results.
- For a review or risk analysis, explain the important gaps and failure modes
  in the requested structure.
- For file-based delivery, use the exact path, schema, and field names from the
  task.

Do not let a requested format narrow the analysis prematurely. Identify the
important risks first, then express them in the required deliverable format.

## Self-check before finishing

Before returning:

- Review the requirement again for overlooked configuration, boundary, state,
  lifecycle, concurrency, recovery, authority, and visible-outcome risks.
- Check that each test point adds a distinct behavior or failure mode.
- Check that every expected result is observable and specific.
- Check the final deliverable against the requested path, structure, and field
  constraints.
- Do not modify the source requirement or other inputs unless the task
  explicitly allows it.
