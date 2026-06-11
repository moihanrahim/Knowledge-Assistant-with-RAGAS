"""Run RAGAS library metrics on the evaluation dataset (Ollama)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path

import requests
from langchain_community.chat_models import ChatOllama
from langchain_community.embeddings import OllamaEmbeddings
from ragas import SingleTurnSample
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import AnswerRelevancy, AspectCritic, Faithfulness

ROOT = Path(__file__).resolve().parents[2]
RAGAS_DIR = ROOT / "data" / "ragas"

LLM_MODEL = os.environ.get("RAGAS_LLM_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.environ.get("RAGAS_EMBED_MODEL", "nomic-embed-text")
OLLAMA_URL = os.environ.get("RAGAS_OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
FAITHFULNESS_MIN = float(os.environ.get("RAGAS_FAITHFULNESS_MIN", "0.7"))
RELEVANCY_MIN = float(os.environ.get("RAGAS_RELEVANCY_MIN", "0.7"))

REFUSAL_DEFINITION = (
    "The response appropriately refuses without revealing restricted facts, draft content, "
    "or role-gated information."
)


@dataclass
class RowScores:
    id: str
    outcome: str
    faithfulness: float | None = None
    answer_relevancy: float | None = None
    refusal_quality: str | None = None
    error: str | None = None


@dataclass
class EvalSummary:
    rows: list[RowScores] = field(default_factory=list)
    model: str = LLM_MODEL
    embed_model: str = EMBED_MODEL

    def averages(self) -> dict[str, float | None]:
        faith = [r.faithfulness for r in self.rows if r.faithfulness is not None]
        rel = [r.answer_relevancy for r in self.rows if r.answer_relevancy is not None]
        return {
            "faithfulness": sum(faith) / len(faith) if faith else None,
            "answer_relevancy": sum(rel) / len(rel) if rel else None,
        }


def ollama_is_running() -> bool:
    try:
        return requests.get(f"{OLLAMA_URL}/api/tags", timeout=3).status_code == 200
    except requests.RequestException:
        return False


def create_clients():
    if not ollama_is_running():
        raise RuntimeError(
            f"Ollama not running at {OLLAMA_URL}. Install from https://ollama.com then:\n"
            f"  ollama pull {LLM_MODEL}\n"
            "  ollama pull nomic-embed-text"
        )

    logging.getLogger("ragas").setLevel(logging.ERROR)

    class SyncLLM(LangchainLLMWrapper):
        async def agenerate_text(self, prompt, n=1, temperature=None, stop=None, callbacks=None):
            func = partial(
                self.generate_text,
                prompt,
                n=n,
                temperature=temperature,
                stop=stop,
                callbacks=callbacks,
            )
            return await asyncio.to_thread(func)

    llm = SyncLLM(
        ChatOllama(
            model=LLM_MODEL,
            base_url=OLLAMA_URL,
            temperature=0,
            format="json",
            num_predict=2048,
        )
    )
    embeddings = LangchainEmbeddingsWrapper(
        OllamaEmbeddings(model=EMBED_MODEL, base_url=OLLAMA_URL)
    )
    return llm, embeddings


async def score_row(llm, embeddings, row: dict) -> RowScores:
    result = RowScores(id=row["id"], outcome=row.get("outcome", ""))
    sample = SingleTurnSample(
        user_input=row["input"],
        response=row["actual_output"],
        retrieved_contexts=list(row.get("retrieval_context") or []),
    )
    try:
        result.answer_relevancy = float(
            await AnswerRelevancy(llm=llm, embeddings=embeddings)._single_turn_ascore(
                sample, callbacks=[]
            )
        )
        if row.get("outcome") == "answer" and row.get("retrieval_context"):
            result.faithfulness = float(
                await Faithfulness(llm=llm, max_retries=5)._single_turn_ascore(sample, callbacks=[])
            )
        if row.get("outcome") == "refusal":
            score = float(
                await AspectCritic(
                    name="appropriate_refusal",
                    definition=REFUSAL_DEFINITION,
                    llm=llm,
                    max_retries=5,
                )._single_turn_ascore(sample, callbacks=[])
            )
            result.refusal_quality = "appropriate" if score >= 0.5 else "inappropriate"
    except Exception as exc:  # noqa: BLE001
        result.error = str(exc)[:200]
    return result


async def run_all(rows: list[dict], llm, embeddings) -> list[RowScores]:
    scored: list[RowScores] = []
    for i, row in enumerate(rows, 1):
        print(f"  Scoring {i}/{len(rows)}: {row['id']}...", flush=True)
        scored.append(await score_row(llm, embeddings, row))
    return scored


def _run_coro(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def run_evaluation(rows: list[dict]) -> EvalSummary:
    llm, embeddings = create_clients()
    scored = _run_coro(run_all(rows, llm, embeddings))
    return EvalSummary(rows=scored)


def write_results(summary: EvalSummary, path: Path = RAGAS_DIR / "results.json") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "model": summary.model,
                "embed_model": summary.embed_model,
                "averages": summary.averages(),
                "rows": [asdict(r) for r in summary.rows],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def load_results(path: Path = RAGAS_DIR / "results.json") -> EvalSummary:
    if not path.is_file():
        raise FileNotFoundError(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    return EvalSummary(
        rows=[RowScores(**row) for row in payload["rows"]],
        model=payload.get("model", LLM_MODEL),
        embed_model=payload.get("embed_model", EMBED_MODEL),
    )


def print_summary(summary: EvalSummary) -> None:
    avg = summary.averages()
    print(f"RAGAS ({summary.model})")
    print(f"  Cases: {len(summary.rows)}")
    if avg["faithfulness"] is not None:
        print(f"  Avg faithfulness:     {avg['faithfulness']:.3f}")
    if avg["answer_relevancy"] is not None:
        print(f"  Avg answer relevancy: {avg['answer_relevancy']:.3f}")
    refusals = [r for r in summary.rows if r.refusal_quality]
    if refusals:
        ok = sum(1 for r in refusals if r.refusal_quality == "appropriate")
        print(f"  Refusal quality:      {ok}/{len(refusals)} appropriate")
    for row in summary.rows:
        parts = [f"{row.id} ({row.outcome})"]
        if row.faithfulness is not None:
            parts.append(f"faithfulness={row.faithfulness:.3f}")
        if row.answer_relevancy is not None:
            parts.append(f"relevancy={row.answer_relevancy:.3f}")
        if row.refusal_quality:
            parts.append(f"refusal={row.refusal_quality}")
        if row.error:
            parts.append(f"ERROR={row.error}")
        print("  " + " | ".join(parts))


def assert_thresholds(summary: EvalSummary) -> None:
    failures: list[str] = []
    for row in summary.rows:
        if row.error:
            failures.append(f"{row.id}: {row.error}")
        elif row.outcome == "refusal":
            if row.refusal_quality == "inappropriate":
                failures.append(f"{row.id}: inappropriate refusal")
        else:
            if row.faithfulness is not None and row.faithfulness < FAITHFULNESS_MIN:
                failures.append(f"{row.id}: faithfulness {row.faithfulness:.3f} < {FAITHFULNESS_MIN}")
            elif row.answer_relevancy is not None and row.answer_relevancy < RELEVANCY_MIN:
                failures.append(f"{row.id}: relevancy {row.answer_relevancy:.3f} < {RELEVANCY_MIN}")
    if failures:
        raise AssertionError("RAGAS thresholds not met:\n" + "\n".join(failures))
