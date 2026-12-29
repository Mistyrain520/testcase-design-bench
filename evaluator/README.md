# Harbor Test Design Evaluator

This package evaluates a list of proposed test points against a hidden,
versioned rubric.

The LLM judge marks each rubric point as `matched` or unmatched. When a rubric
point has an `expected` field, one candidate point's `scenario` and `expected`
must jointly satisfy it. When `expected` is omitted, matching the candidate
scenario is sufficient. Numeric scores are calculated deterministically from
the matched weights and normalized to a score out of 100.

Matching is many-to-many: one candidate test point may satisfy multiple rubric
points. Each matched rubric point contributes its weight once, regardless of how
many candidate points provide the same evidence.

Terminal Mermaid nodes without a positive-integer weight are documentation only
and are omitted from the compiled runtime rubric.

## Runtime inputs

- Candidate: `/app/output/test-points.json`
- Rubric: `/tests/rubric.json`
- Judge connection:
  - `HARBOR_JUDGE_API_KEY`
  - `HARBOR_JUDGE_BASE_URL`
  - `HARBOR_JUDGE_MODEL`
- Output: `/logs/verifier/reward.json`, containing one numeric `score`
- Diagnostics: `/logs/verifier/judge-details.json`

The candidate contract is:

```json
{
  "schema_version": "1.0",
  "test_points": [
    {
      "id": "TP-01",
      "scenario": "修改策划配表中的宝箱刷新时间",
      "expected": "服务端使用新配置，客户端展示和倒计时同步变化"
    }
  ]
}
```

## Exit behavior

- `0`: the candidate was evaluated and a reward file was written.
- `2`: the judge service or judge response failed. This is verifier
  infrastructure failure, not a zero score for the candidate.
