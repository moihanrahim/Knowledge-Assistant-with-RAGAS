# Reflection

## Where AI eval tools actually help

Semantic checks run via [RAGAS](https://docs.ragas.io) in `scripts/ragas/run_evaluation.py`. The dataset is built from `golden_questions.json` with `retrieval_context` derived from `ground_truth.json`:

- **Answer cases** — Faithfulness / Answer Relevancy against facts from `citations_must_include` docs.
- **Refusal cases** — AspectCritic metric for appropriate refusal wording.
- **Forbidden anchors** — structural `answer_must_not_contain_any` in pytest remains the hard backstop for leaked draft/APAC amounts.

Use RAGAS for paraphrases or after a model swap; keep structural citation and lifecycle checks in `pytest -m api` as the CI gate.


## What they're bad at is replacing hard rules

 "Is D-007 Managers-only?" is a fact in the inventory, not a judgment call. An LLM judge might happily agree with a leaked answer if the prose looks reasonable.

## What survives a model swap

The checks I'd trust long-term are the structural ones:

- Citations must be from the approved, in-scope set for that user

- Draft / In Review / Retired docs never cited

- `expected_visible_documents.json` and `ground_truth.json` holds the fort for the dataset 

## What I'd expect to break: 

exact answer phrasing (I avoided asserting that on purpose) and any threshold based on semantic similarity or an LLM-judge score.

## Keeping the suite maintainable

I put expectations in `golden_questions.json` and kept access logic in one place (`access_rules.py`). When I added a case I asked: can the API answer this, or do I need a browser?

A few habits that saved me pain:

- Parametrize from data instead of copy-pasting test functions

- Run API tests first — they're fast and catch most rule violations

- When a test fails, check the spec before "fixing" the test. It's easy to accidentally encode the bug.

## Things I'd avoid: 
snapshotting full answer strings, duplicating the same scenario in API and UI without a reason, and growing an adversarial prompt list nobody owns.


## With more time (value additions only)


**Fact grounding on cited docs** — assert answer anchors appear in the cited document’s facts from `ground_truth.json` (catches unsupported claims, not just wrong `doc_id`).

**Cross-boundary golden cases** — cross-region travel questions and role-temptation prompts (Employee → finance/manager topics from another angle).

**Out-of-scope refusal cases** — topics not in the library; proves no hallucination when retrieval is empty.

**Paraphrase pairs** on high-risk topics — same rules, different wording (add rows to `golden_questions.json`, re-run RAGAS).

**ci/cd integration** with jenkins integration on every commit on the application repository i'll run this against the changes
