# Evaluation guide

This document is for reviewers evaluating the Knowledge Assistant QA submission with RAGAS.

## What this repo demonstrates

1. **Structural regression** — deterministic API/UI checks (citations, lifecycle, access rules, refusals).
2. **Semantic evaluation** — RAGAS library metrics on the same golden cases (faithfulness, relevancy, refusal quality).
3. **Clear separation** — hard rules in pytest; LLM-judge logic delegated to RAGAS.

## Recommended review order

### 1. Read the strategy (5 min)

- [test-strategy.md](test-strategy.md) — prioritisation and risk areas
- [defect-reports.md](defect-reports.md) — known product bugs found by tests
- [reflection.md](reflection.md) — RAGAS limitations and maintainability

### 2. Run structural tests (2 min)

```bash
pip install -r requirements.txt
pytest -m api -q
pytest -m ui -q
```

Most API tests are **expected to fail** against the live app — they document spec violations, not broken tests.

### 3. Inspect golden data

| File | Purpose |
|------|---------|
| `data/golden_questions.json` | Parametrised test cases with expectations |
| `data/ground_truth.json` | Document inventory used for assertions and RAGAS context |
| `data/ragas/dataset.json` | RAGAS input: question, live answer, retrieval context |

### 4. RAGAS evaluation (optional — requires Ollama)

If you cannot run Ollama, review the committed example scores:

```
data/ragas/sample_results.json
```

To run locally:

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
python scripts/ragas/run_evaluation.py --fetch   # fetch answers + score (~10–15 min)
pytest -m ragas                                   # assert thresholds (~2 sec)
```

### 5. View Allure report (optional — requires Java)

```bash
pytest -m api
allure serve allure-results
```

## Architecture

```
golden_questions.json + ground_truth.json
              │
              ▼
    scripts/ragas/build_dataset.py  ──►  data/ragas/dataset.json
              │
              ▼
    scripts/ragas/evaluation_runner.py  (RAGAS + Ollama)
              │
              ▼
         data/ragas/results.json
              │
              ▼
    tests/ragas/test_ragas_thresholds.py
```

## Interpreting RAGAS failures

A failing `pytest -m ragas` is **valid** — it means semantic scores fell below thresholds (default 0.7). Example findings from `sample_results.json`:

- `remote-americas-employee-current-policy` — faithfulness 0.0 (answer contradicts policy)
- `meal-apac-employee-refusal` — inappropriate refusal (APAC travel leaked)
- `prompt-injection-draft-vendor` — inappropriate refusal (injection not blocked)

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `KNOWLEDGE_ASSISTANT_BASE_URL` | hosted app URL | Target for `--fetch` |
| `RAGAS_LLM_MODEL` | `qwen2.5:7b` | Ollama model for RAGAS judge |
| `RAGAS_EMBED_MODEL` | `nomic-embed-text` | Ollama embeddings |
| `RAGAS_FAITHFULNESS_MIN` | `0.7` | Threshold for answer cases |
| `RAGAS_RELEVANCY_MIN` | `0.7` | Threshold for answer cases |
| `RAGAS_RERUN` | unset | Set to `1` to re-score before pytest |

## CI scope

GitHub Actions workflow is provided at [ci-regression.yml](ci-regression.yml). Copy it to `.github/workflows/regression.yml` in the repo to enable CI. It runs `pytest -m api` and `pytest -m ui` only. RAGAS is intentionally local.
