# TestDesignBench

English | [简体中文](README.zh-CN.md)

## Overview

TestDesignBench is a requirement-driven test design benchmark built on
[Harbor](https://github.com/harbor-framework/harbor).

It evaluates whether an Agent or a test design Skill can identify test scenarios,
boundaries, exceptions, recovery, and client/server consistency issues from a product
requirement document that is not 100% complete, and produce observable, decidable expected
results.

All tasks live under `dataset` and share the same evaluation process:

1. Harbor passes the task's `instruction.md` content directly to the Agent as the task prompt.
2. The Agent reads `/app/requirements.md` inside the container as instructed.
3. The Agent writes `/app/output/test-points.json` as required by the task.
4. The hidden grader reads `tests/rubric.json`.
5. A LLM Judge decides whether each hidden rubric point is hit by the candidate test points.
6. Deterministic code computes a score out of 100 from the matched weights.

Outputs from different skills or agents may differ; after generation they are normalized
into a standard format. Scoring does not require the Agent to use the same categorization,
ordering, mind-map structure, or wording as the author. One test point can hit multiple
rubric points; when the same rubric point is covered by multiple test points, its weight
is counted only once.

## How to run the evaluation

### 1. Prepare the environment

This guide assumes the repositories are placed side by side:

```text
D:\github\
├── harbor\                 # Harbor source repository
└── testcase-design-bench\  # this repository
```

Prepare the following:

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- a running Docker Desktop / Docker daemon
- a DeepSeek API Key for the example configs; the Agent and Judge can also use other LLMs

Enter this repository and install dependencies:

```powershell
Set-Location "D:\github\testcase-design-bench"

uv sync
npm ci
```

`npm ci` only installs the official Mermaid parser; the verifier at task runtime does not
need Node.js.

### Configure the Agent and Judge models

The Agent and Judge are two independent configurations. They are not required to use the
same model, the same provider, or the same API Key. The current examples simply point both
to `DEEPSEEK_API_KEY` for convenience.

This repository uses two separate config files, and the task is specified at runtime:

| Purpose | Config file |
| --- | --- |
| Agent, model, and mounted skill | `configs/agent-codex-deepseek.yaml` |
| Judge model, endpoint, and credentials | `configs/judge-deepseek.yaml` |
| Task to evaluate | specified at runtime via `-p dataset\<task>` |

`configs/agent-codex-deepseek.yaml` configures the Codex Agent, model, endpoint, API Key
environment variable, API format, and `skills/test-case-design`.

`configs/judge-deepseek.yaml` only declares the Judge's `verifier.env`.

The current Agent and Judge examples both reference `DEEPSEEK_API_KEY`, but that is just
the current setup. Editing the Agent config lets you use other models or providers;
editing the Judge config lets you use a different Judge model and credentials separately.

The Judge endpoint must be compatible with OpenAI's `POST /chat/completions`. The Agent's
model config must follow the field requirements of the corresponding Harbor Agent.

To run the example configs in the current terminal, set:

```powershell
$env:DEEPSEEK_API_KEY = "your DeepSeek API Key"
```

If the Agent and Judge use different credentials, change the environment variable names in
their respective configs and set the corresponding variables in the terminal. Credentials
only live in the current terminal environment; do not write them into repository files.

### 2. Compile and check the hidden rubric

After editing a task's `tests/rubric.mmd`, generate the corresponding `tests/rubric.json`
with:

```powershell
uv run compile-rubric tcd-game-001
uv run compile-rubric tcd-ecommerce-001
```

Or compile all tasks that contain a `rubric.mmd` in one go:

```powershell
uv run compile-rubric
```

Check that the committed JSON matches the MMD:

```powershell
uv run compile-rubric --check
```

### 3. Run the evaluation

First enter this repository in PowerShell:

```powershell
Set-Location "D:\github\testcase-design-bench"
$env:DEEPSEEK_API_KEY = "your DeepSeek API Key"
```

Both approaches below use the same inputs, task, skill, and Judge config; they differ only
in where the Harbor command runs from.

#### Option A: Run with the local Harbor source repository

This runs the locally cloned Harbor source directly, which suits developing and debugging
Harbor or this benchmark:

```powershell
$Harbor = "D:\github\harbor"
$Bench = "D:\github\testcase-design-bench"
$Task = "tcd-game-001"  # or change to tcd-ecommerce-001

# Run the game task
uv run --project $Harbor harbor run `
  -c "$Bench\configs\agent-codex-deepseek.yaml" `
  -c "$Bench\configs\judge-deepseek.yaml" `
  -p "$Bench\dataset\$Task" `
  --job-name "$Task-smoke"
```

`uv run --project $Harbor harbor` uses the local `D:\github\harbor` source, not the
Harbor CLI already installed on the system. To evaluate the ecommerce task, change `$Task`
to `tcd-ecommerce-001`.

To take multiple samples, add `-k`, for example:

```powershell
uv run --project $Harbor harbor run `
  -c "$Bench\configs\agent-codex-deepseek.yaml" `
  -c "$Bench\configs\judge-deepseek.yaml" `
  -p "$Bench\dataset\tcd-ecommerce-001" `
  -k 3 `
  --job-name "tcd-ecommerce-001-k3"
```

#### Option B: Run with the official Harbor tool

This installs the officially released Harbor CLI first; the command does not need to point
at a local Harbor source repository.

Install or upgrade the Harbor tool:

```powershell
uv tool install harbor
# if already installed:
uv tool upgrade harbor
```

Confirm the command comes from the official tool:

```powershell
harbor --version
```

Enter this repository and specify the Agent config, Judge config, and task directly:

```powershell
Set-Location "D:\github\testcase-design-bench"
$Task = "tcd-game-001"  # or change to tcd-ecommerce-001

harbor run `
  -c "configs\agent-codex-deepseek.yaml" `
  -c "configs\judge-deepseek.yaml" `
  -p "dataset\$Task" `
  --job-name "$Task-smoke"
```

You can likewise add `-k 3` for multiple samples. Both approaches require the current
directory to be the root of this repository and the Docker daemon to be running.

### 4. View the results

Jobs are written to `jobs/<job-name>/` in this repository by default:

```text
jobs/<job-name>/
├── result.json                  # Job summary, average score, errors, and token stats
└── <task-name>__<suffix>/
    ├── result.json              # result of a single Trial
    ├── trial.log                # environment, Agent, and verification logs
    ├── agent/
    │   ├── codex.txt            # raw Codex event output
    │   └── trajectory.json      # normalized execution trajectory
    ├── artifacts/app/output/
    │   └── test-points.json     # final Agent deliverable
    └── verifier/
        ├── reward.json          # final score
        └── judge-details.json   # matched, evidence, and reasoning for each rubric point
```

To see the final score:

```powershell
Get-Content "jobs\<job-name>\<trial>\verifier\reward.json"
```

For example:

```json
{
  "score": 55.26
}
```

For scoring details, see `verifier\judge-details.json`; for the Agent's complete answer,
see `artifacts\app\output\test-points.json`.

## How to contribute a task

### Contributing a task with an agent assistant

The contribution workflow is actually simple: write `requirements.md`, draw the test
points in XMind (optional), click the root node in XMind, Ctrl+C, then paste into
`tests/rubric.mmd` (without XMind you need to write MMD by hand; an XMind mind map is
recommended). Finally run `uv run compile-rubric <task-id>`, and you're done.

- Tell your agent assistant to initialize your task by following existing tasks
- In the task directory, describe your requirement in `requirements.md` (close to a real
  requirement, similar to the kind of requirement documents you see at work; usually such
  documents are not perfect)
- Under `authoring/`, draw the mind map in XMind and write down the reference-answer test
  points
- Run `uv run compile-rubric <task-id>` to generate `tests/rubric.json`
- Now you can have your agent assistant review your task and try running the verification

### Task directory structure

Put new tasks under `dataset/` with a unique name, for example
`dataset/tcd-<domain>-<nnn>/`:

```text
dataset/<task-id>/
├── README.md
├── task.toml
├── instruction.md
├── environment/
│   ├── Dockerfile
│   ├── requirements.md
│   └── images/                  # optional: UI images referenced by the requirement
├── tests/
│   ├── Dockerfile
│   ├── evaluate.py
│   ├── test.sh
│   ├── rubric.mmd              # hand-edited hidden scoring rules
│   ├── rubric.json             # generated from rubric.mmd
│   └── vendor/                 # auto-synced evaluator
├── authoring/                   # optional: XMind and other authoring sources
└── solution/                    # optional: Oracle reference solution
```

### 1. Define the task

In `task.toml`, fill in a unique task name, description, keywords, difficulty, timeouts,
and environment settings. Each task should focus on a relatively independent business
module; avoid putting an entire product flow into one task.

### 2. Write the requirement and task instruction

`environment/requirements.md` is the only product input the Agent can see. It should
imitate a real requirement document; do not put test methods or hidden rubric points in it.

If UI images are needed, put them in `environment/images/`, reference them by relative
path in the requirement document, and copy them in the environment Dockerfile:

```dockerfile
COPY requirements.md /app/requirements.md
COPY images /app/images
```

`instruction.md` is only responsible for:

- specifying the input file.
- requiring use of the `$test-case-design` skill.
- specifying the output path `/app/output/test-points.json`.
- specifying the JSON structure `id / scenario / expected`.

Do not list the risk points to cover or test methods in `instruction.md`, otherwise it
contaminates the Skill evaluation results.

### 3. Write the hidden scoring rules

Write hidden rules into `tests/rubric.mmd`. Categories can be nested arbitrarily; scoring
leaves support:

```text
scenario => expected(weight)
```

or scenario only:

```text
scenario(weight)
```

Rules:

- Both `(5)` and the full-width Chinese `（5）` are accepted.
- A leaf without a weight is a note and is not written into `rubric.json`.
- You can copy an indented outline from XMind and paste it directly.
- Markdown headings, lists, numbering, checkboxes, Tab/space indentation, and code fences
  are supported.
- The compiler first checks syntax with the official Mermaid parser, then runs rubric
  structure checks.

Compile and check:

```powershell
uv run compile-rubric <task-id>
uv run compile-rubric --check <task-id>
```

The original XMind file can be kept under `authoring/` as a design record; it is authoring
material and does not enter the Agent or verifier container. The rules used at runtime are
`tests/rubric.mmd` and the generated `tests/rubric.json`.

### 4. Wire up the shared verifier

Copy `tests/Dockerfile`, `tests/evaluate.py`, and `tests/test.sh` from an existing task:

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY . /tests/
```

`test.sh` scores `/app/output/test-points.json` using `/tests/rubric.json` and writes:

```text
/logs/verifier/reward.json
/logs/verifier/judge-details.json
```

If you modify the shared code under `evaluator/`, run:

```powershell
uv run sync-evaluator
```

This command syncs the canonical evaluator into every task's `tests/vendor/`. Do not edit
vendor directories by hand.

### 5. Update the dataset manifest

After changing a task's content, update the content digest in `dataset/dataset.toml` with
Harbor:

```powershell
uv run --project "D:\github\harbor" harbor sync `
  "D:\github\testcase-design-bench\dataset"
```

### 6. Pre-submission checks

```powershell
uv run pytest
uv run compile-rubric --check
uv run ruff check .
uv run ty check
```

Run at least one smoke test of the new task with a real model, and check:

- Whether the Agent successfully read and used `$test-case-design`.
- Whether `test-points.json` meets the structure requirements.
- Whether the Judge returns results for every rubric point normally.
- Whether there are obvious missed judgments, double counting, or rubric points that cannot
  be derived from the requirement and professional experience.
- Whether `reward.json` contains only a single `score` between 0 and 100.

Do not commit API Keys, `.env`, `.venv/`, `node_modules/`, or `jobs/` to the repository.
