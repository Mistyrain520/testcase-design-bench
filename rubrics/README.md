# Rubric sources

Runtime rubrics belong in each task's verifier directory:

```text
dataset/<task>/tests/rubric.json
```

Human-edited sources can live under `rubrics/`. `scripts/compile_rubric.py`
validates a structured YAML source and writes the runtime JSON file.

Example:

```powershell
uv run --with pyyaml python scripts/compile_rubric.py `
  rubrics/timed-chest.yaml `
  dataset/<task>/tests/rubric.json
```

A visual mind map is useful for review, but a proprietary binary mind-map file
is a poor canonical source. Prefer a structured outline/JSON/YAML source and
commit a Mermaid mind map or exported image only as documentation.
