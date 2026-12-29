# TestDesignBench

A Harbor benchmark for evaluating test-management agents on requirement-driven
test case design.

## Current suites

- `mistyrain520/tcd-game-001`: test-point design for a configurable timed
  online-chest feature with 5/10/30/60-minute thresholds and daily reset.
- `mistyrain520/tcd-ecommerce-001`: test case design for an e-commerce checkout flow.

## Repository layout

```text
dataset/
├── dataset.toml
├── tcd-game-001/
└── tcd-ecommerce-001/
```

Each task provides a requirement document inside the agent environment. The
timed-chest task asks for a compact list of test points at:

```text
/app/output/test-points.json
```

The timed-chest verifier uses `harbor-testdesign-evaluator`: an LLM judge maps
candidate test points to a hidden rubric and deterministic code computes the
scores. The e-commerce task still has the initial structural scaffold and needs
its own rubric and verifier wiring.

## Shared evaluator

```powershell
uv run --project evaluator pytest
```

Runtime Judge configuration:

```text
HARBOR_JUDGE_API_KEY
HARBOR_JUDGE_BASE_URL
HARBOR_JUDGE_MODEL
```

The endpoint must expose OpenAI-compatible `POST /chat/completions`.

Regenerate a task rubric from its YAML source:

```powershell
uv run --with pyyaml python scripts/compile_rubric.py `
  rubrics/timed-chest.yaml `
  dataset/tcd-game-001/tests/rubric.json
```

After changing shared evaluator code, synchronize its verifier copy:

```powershell
python scripts/sync_evaluator.py dataset/tcd-game-001/tests
```

## Run locally

From a Harbor source checkout:

```powershell
uv run harbor run `
  -p "D:\github\testcase-design-bench\dataset\tcd-game-001" `
  -a codex `
  -m "<provider/model>"
```

The same command works with the e-commerce task path. No API keys belong in this
repository.
