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

The timed-chest verifier uses `harbor-testdesign-evaluator`: an LLM judge marks
each hidden rubric point as matched or unmatched, then deterministic code
computes a weighted score out of 100. The e-commerce task still has the initial
structural scaffold and needs its own rubric and verifier wiring.

## Shared evaluator

```powershell
uv sync
uv run pytest
```

Install the lightweight authoring tools once:

```powershell
npm ci
```

Runtime Judge configuration:

```text
HARBOR_JUDGE_API_KEY
HARBOR_JUDGE_BASE_URL
HARBOR_JUDGE_MODEL
```

The endpoint must expose OpenAI-compatible `POST /chat/completions`.

`configs/judge-deepseek.yaml` provides the DeepSeek Judge configuration for a
Harbor Job. It references `${DEEPSEEK_API_KEY}` from the host environment and
does not store a literal credential:

```powershell
uv run harbor run `
  -c "D:\github\harbor\codex-deepseek.yaml" `
  -c "D:\github\testcase-design-bench\configs\judge-deepseek.yaml" `
  -p "D:\github\testcase-design-bench\dataset\tcd-game-001"
```

The second `-c` file injects the Judge settings into the verifier environment,
so separate `--ve HARBOR_JUDGE_*` arguments are no longer required. To use an
independent Judge credential, set `HARBOR_JUDGE_API_KEY` in that host
environment and replace the YAML reference with `${HARBOR_JUDGE_API_KEY}`.

Each task keeps its editable rubric source in `tests/rubric.mmd`. Categories may
be nested to any depth. A terminal scoring leaf may specify both scenario and
expected:

```text
scenario => expected(weight)
```

If no separate expected field is needed, omit `=>` and the whole leaf becomes
the scenario-only criterion:

```text
scenario(weight)
```

Weights accept both ASCII and Chinese parentheses, for example `(5)` or
`（5）`.

`rubric.mmd` may be the raw indented outline copied from XMind, without a
`mindmap` declaration, metadata comment, or explicit root node. The compiler
adds those only in memory for official Mermaid syntax validation and never
rewrites the source file. Complete Mermaid mindmap documents remain supported.
It also normalizes common clipboard representations: Markdown headings,
hyphen/star/plus/Unicode/numbered lists, task checkboxes, Tab or space
indentation, and an outer Markdown code fence.

For scenario-only criteria, the judge awards the weight when a candidate
scenario matches. For two-part criteria, both scenario and expected must match.

A terminal node without a scoring weight is treated as visible documentation:
compilation succeeds, but the note is not written to `rubric.json` and cannot
affect scoring.

Regenerate one task's runtime rubric after editing its mindmap:

```powershell
uv run compile-rubric tcd-game-001
```

Compilation first checks Mermaid syntax with the official `mermaid` npm parser,
then applies the rubric structure checks. Syntax errors are printed to stderr
with line and column information, and no output file is written.

The task argument also accepts the full name:

```powershell
uv run compile-rubric mistyrain520/tcd-game-001
```

Omit the task to compile every task under `dataset/` that has a
`tests/rubric.mmd`; tasks without that file are skipped:

```powershell
uv run compile-rubric
```

Verify all committed JSON files without rewriting them:

```powershell
uv run compile-rubric --check
```

After changing shared evaluator code, synchronize it into every task verifier:

```powershell
uv run sync-evaluator
```

## Evaluate the test-design skill

The reusable methodology lives in `skills/test-case-design/SKILL.md`. It is a
general software test-design skill and does not prescribe a file name or output
schema. The task instruction defines the required `test-points.json` contract
and explicitly requires Codex to read and use `$test-case-design`.
`configs/eval-tcd-game-skill.yaml` mounts that skill into the Agent container so
the requirement cannot be satisfied accidentally without the skill.

From the TestDesignBench repository:

```powershell
$env:PYTHONUTF8 = "1"
$env:DEEPSEEK_API_KEY = "YOUR_DEEPSEEK_API_KEY"

uv run --project "D:\github\harbor" harbor run `
  -c "configs\eval-tcd-game-skill.yaml" `
  --job-name tcd-game-001-with-skill
```

`--project` runs the Harbor source checkout directly while relative paths in
the TestDesignBench config refer to this repository. The config mounts the
skill, selects `dataset/tcd-game-001`, configures Codex, and injects the
DeepSeek Judge settings. Add `-k 3` to measure variance across three samples.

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
