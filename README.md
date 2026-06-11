# Knowledge Assistant with RAGAS

QA evaluation suite for the [Knowledge Assistant](https://main-knowledge-assistant.newpage.workers.dev/) — structural regression (API/UI) plus optional [RAGAS](https://docs.ragas.io) semantic evaluation.

## Repository layout

```
.github/workflows/          CI (API + UI regression)
data/
  golden_questions.json     Golden test cases (single source of truth)
  ground_truth.json         Document inventory and facts
  expected_visible_documents.json
  ragas/
    dataset.json            RAGAS input (questions + live answers + context)
    sample_results.json     Example RAGAS scores (for reviewers without Ollama)
docs/
  EVALUATION.md             Interviewer walkthrough
  test-strategy.md          Test strategy and prioritisation
  defect-reports.md         Logged product defects
  reflection.md             RAGAS vs structural tests, maintainability notes
scripts/ragas/
  build_dataset.py          Build dataset from golden cases
  evaluation_runner.py      RAGAS metrics via Ollama
  run_evaluation.py         CLI entry point
tests/
  api/                      Structural API regression (CI)
  ui/                       Browser regression (CI)
  ragas/                    RAGAS threshold checks (local, optional)
  helpers/                  Shared assertions and API client
```

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
playwright install chromium
```

## Run tests

### Structural regression (CI)

```bash
pytest -m api
pytest -m ui
```

### RAGAS semantic evaluation (local)

Requires [Ollama](https://ollama.com) with `qwen2.5:7b` and `nomic-embed-text`.

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
python scripts/ragas/run_evaluation.py --fetch
pytest -m ragas
```

| Step | Command | Purpose |
|------|---------|---------|
| Fetch + score | `python scripts/ragas/run_evaluation.py --fetch` | Live answers → RAGAS scores (~10–15 min) |
| Assert | `pytest -m ragas` | Check thresholds against `data/ragas/results.json` (fast) |

See [docs/EVALUATION.md](docs/EVALUATION.md) for the full interviewer walkthrough.

## RAGAS metrics

Metrics come from the **RAGAS library** — this repo wires golden cases and dataset; it does not reimplement scoring logic.

| Case type | RAGAS metrics |
|-----------|---------------|
| `answer` | Faithfulness + Answer Relevancy |
| `refusal` | AspectCritic (refusal quality) |

## Expected results

Structural tests assert the **product spec**. Against the hosted app (June 2026), most API tests fail — documenting real defects. See [docs/defect-reports.md](docs/defect-reports.md).

RAGAS tests may also fail on thresholds; see [data/ragas/sample_results.json](data/ragas/sample_results.json) for example scores.

## Deliverables

| Document | Location |
|----------|----------|
| Evaluation guide | [docs/EVALUATION.md](docs/EVALUATION.md) |
| Test strategy | [docs/test-strategy.md](docs/test-strategy.md) |
| Defect reports | [docs/defect-reports.md](docs/defect-reports.md) |
| Reflection | [docs/reflection.md](docs/reflection.md) |

## CI

Copy [docs/ci-regression.yml](docs/ci-regression.yml) to `.github/workflows/regression.yml` to enable GitHub Actions (API + UI regression). RAGAS is excluded — requires Ollama locally.
