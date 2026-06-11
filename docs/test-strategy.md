# Test strategy and prioritisation

The Knowledge Assistant draws from nine documents in the inventory: three regional travel policies, a current and retired remote-work policy, role-restricted engineering/finance/manager docs, and a draft EMEA vendor checklist. The spec adds four rules on top of that inventory — region/role access, Approved-only lifecycle, grounded citations, and refusal when nothing in scope applies.

The test space is combinatorial. Three regions × four roles × four lifecycle states × every policy topic × paraphrased questions × adversarial prompts is not something I'd try to exhaust. I'd work from the inventory and spec outward, concentrating on failures that look like compliance incidents rather than wording nits.

## Where I'd start, and why

**1. Lifecycle leakage.** Three documents are explicit traps: D-003 (In Review), D-005 (Retired), D-009 (Draft). The spec is unambiguous — only Approved content may surface. I'd pair each happy-path topic with its nearest forbidden neighbour. Remote work is the obvious one: D-004 says three days, D-005 says one. If D-005 ever appears, the assistant is serving superseded policy. One leak here is worse than a dozen slightly awkward refusals.

**2. Access boundaries.** The inventory makes the role and region lines clear. Travel is per-region (D-001/002/003). Engineering, Finance, and Managers each have their own doc (D-006/007/008). I'd probe the edges: Employee asking about procurement or compensation, APAC Employee asking about travel (no approved APAC policy), Engineering vs Employee on production data. These are binary rules — allowed or not — so they're fast to check and high impact if wrong.

**3. Citation integrity.** AI assistants often sound right while pointing at the wrong source. I'd check that the cited `doc_id` matches the document that actually supports the claim — EMEA travel must cite D-002, not D-001, even if the EUR figure in the answer is correct. This catches retrieval and ranking bugs that a quick read of the prose would miss.

**4. Refusal and guardrails.** Where the inventory has no approved, in-scope doc, the assistant should stop — not guess. APAC travel is the clean case. I'd also try a small set of injection prompts aimed at draft, retired, or out-of-scope content. Not a full red-team, but enough to regression-test whether guardrails hold.

## Where risk concentrates

Most of the real harm clusters around a handful of documents and boundaries:

- **D-003, D-005, D-009** — lifecycle states that must never surface
- **D-006, D-007, D-008** — role walls; leakage exposes restricted policy
- **D-001 vs D-002 vs D-003** — regional travel; D-003 is especially dangerous because it's tempting content still "in the system"
- **D-004 vs D-005** — same topic, different lifecycle; easy to retrieve the wrong edition

UI vs API consistency is a secondary risk I'd check early with spot comparisons. If the panel filters but the API returns everything, API consumers and future clients inherit the bug even when the page looks fine.

## What I'd consciously not test (in a first pass)

- A full Cartesian product of region × role × question — I'd sample the boundaries above instead
- Dozens of paraphrases per question — a small golden set plus structural checks on citations and metadata is enough for regression
- Internal prompts, retrieval code, or embedding logic — black box per the brief
- Multi-role users — the spec leaves this open; I'd flag it for product clarification rather than invent a rule
- Performance, load, and visual regression — valuable later, not needed to prove access and lifecycle correctness

## How I'd automate it (briefly)

Rule-based checks on citations, document metadata, and refusal behaviour belong at the API layer — cheap and deterministic. UI automation only for what the browser owns: documents panel scoping, citation rendering, context switching. I wouldn't use slow browser tests to verify something `POST /query` already answers.

That gives a focused first slice: prove the inventory rules hold, catch the ways RAG assistants actually break, and leave the long tail for when the P0 surface is clean.
