# Harbor Test Design Evaluator

This package evaluates a list of proposed test points against a hidden,
versioned rubric.

The LLM judge only maps candidate points to rubric checkpoints and labels each
mapping as `correct`, `partial`, `wrong`, or `missing`. Numeric scores are
calculated deterministically from those labels.

## Runtime inputs

- Candidate: `/app/output/test-points.json`
- Rubric: `/tests/rubric.json`
- Judge connection:
  - `HARBOR_JUDGE_API_KEY`
  - `HARBOR_JUDGE_BASE_URL`
  - `HARBOR_JUDGE_MODEL`
- Output: `/logs/verifier/reward.json`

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
