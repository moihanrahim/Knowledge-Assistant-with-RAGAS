"""Build the RAGAS evaluation dataset from golden test cases."""

from __future__ import annotations

import json
import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAGAS_DIR = DATA_DIR / "ragas"
RAGAS_DATASET_PATH = RAGAS_DIR / "dataset.json"
DEFAULT_BASE_URL = os.environ.get(
    "KNOWLEDGE_ASSISTANT_BASE_URL",
    "https://main-knowledge-assistant.newpage.workers.dev",
).rstrip("/")


def load_json(name: str) -> dict | list:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def load_ragas_dataset() -> list[dict]:
    return json.loads(RAGAS_DATASET_PATH.read_text(encoding="utf-8"))


def save_ragas_dataset(rows: list[dict]) -> None:
    RAGAS_DIR.mkdir(parents=True, exist_ok=True)
    RAGAS_DATASET_PATH.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def retrieval_context_for_case(case: dict, ground_truth: dict) -> list[str]:
    by_id = {doc["doc_id"]: doc for doc in ground_truth["documents"]}
    expect = case["expect"]
    doc_ids = list(expect.get("citations_must_include", []))
    if not doc_ids and expect.get("outcome") == "refusal":
        doc_ids = list(expect.get("citations_must_not_include", []))
    lines: list[str] = []
    for doc_id in doc_ids:
        doc = by_id[doc_id]
        facts = ", ".join(doc["facts"])
        lines.append(
            f"{doc_id} — {doc['title']} "
            f"({doc['lifecycle_state']}, {doc['region']}, {doc['audience']}): {facts}"
        )
    return lines


def build_ragas_dataset(*, fetch: bool, base_url: str = DEFAULT_BASE_URL) -> list[dict]:
    golden = load_json("golden_questions.json")
    ground_truth = load_json("ground_truth.json")
    session = requests.Session() if fetch else None
    rows: list[dict] = []

    for case in golden:
        if case.get("layer") != "api" or not case.get("question"):
            continue
        row = {
            "id": case["id"],
            "input": case["question"],
            "outcome": case["expect"].get("outcome", ""),
            "retrieval_context": retrieval_context_for_case(case, ground_truth),
            "actual_output": "",
        }
        if fetch and session is not None:
            response = session.post(
                f"{base_url.rstrip('/')}/query",
                headers={
                    "X-User-Region": case["region"],
                    "X-User-Role": case["role"],
                    "Content-Type": "application/json",
                },
                json={"question": case["question"]},
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            row["actual_output"] = payload.get("answer", "")
        rows.append(row)

    return rows


def rows_with_responses(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row.get("actual_output")]
