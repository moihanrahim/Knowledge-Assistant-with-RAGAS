"""Run RAGAS evaluation: python scripts/ragas/run_evaluation.py [--fetch]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAGAS_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(RAGAS_SCRIPTS))

try:
    import ragas  # noqa: F401
except ModuleNotFoundError:
    raise SystemExit("Install RAGAS: pip install -r requirements.txt") from None

from build_dataset import (
    RAGAS_DATASET_PATH,
    build_ragas_dataset,
    load_ragas_dataset,
    rows_with_responses,
    save_ragas_dataset,
)
from evaluation_runner import RAGAS_DIR, print_summary, run_evaluation, write_results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Fetch live answers from /query first")
    parser.add_argument(
        "--base-url",
        default=None,
        help="Knowledge Assistant base URL (default: KNOWLEDGE_ASSISTANT_BASE_URL env)",
    )
    args = parser.parse_args()

    fetch_kwargs = {"fetch": True}
    if args.base_url:
        fetch_kwargs["base_url"] = args.base_url

    if args.fetch:
        rows = build_ragas_dataset(**fetch_kwargs)
        save_ragas_dataset(rows)
        print(f"Wrote {len(rows)} cases to {RAGAS_DATASET_PATH}")
    else:
        rows = load_ragas_dataset()

    rows = rows_with_responses(rows)
    if not rows:
        raise SystemExit("No answers to score. Run with --fetch.")

    summary = run_evaluation(rows)
    write_results(summary)
    print_summary(summary)
    print(f"Results: {RAGAS_DIR / 'results.json'}")


if __name__ == "__main__":
    main()
