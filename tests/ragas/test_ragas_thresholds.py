"""RAGAS semantic evaluation — asserts thresholds on pre-computed scores."""

import json
import os
import subprocess
import sys
from pathlib import Path

import allure
import pytest

ROOT = Path(__file__).resolve().parents[2]
RAGAS_SCRIPTS = ROOT / "scripts" / "ragas"
if str(RAGAS_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(RAGAS_SCRIPTS))

pytest.importorskip("ragas")
pytestmark = pytest.mark.ragas

RESULTS_PATH = ROOT / "data" / "ragas" / "results.json"
RUN_EVAL_SCRIPT = RAGAS_SCRIPTS / "run_evaluation.py"


def _rerun_via_cli() -> None:
    """Score in a subprocess — avoids pytest asyncio plugin deadlocks on Windows."""
    proc = subprocess.run(
        [sys.executable, str(RUN_EVAL_SCRIPT)],
        cwd=ROOT,
        check=False,
    )
    if proc.returncode != 0:
        pytest.fail(f"run_evaluation.py exited {proc.returncode}")


@pytest.fixture(scope="session")
def ragas_summary():
    from evaluation_runner import load_results, ollama_is_running

    if os.environ.get("RAGAS_RERUN") == "1":
        if not ollama_is_running():
            pytest.skip("Ollama not running (RAGAS_RERUN=1)")
        _rerun_via_cli()

    if not RESULTS_PATH.is_file():
        pytest.skip("Run: python scripts/ragas/run_evaluation.py --fetch")
    return load_results(RESULTS_PATH)


def test_ragas_golden_thresholds(ragas_summary):
    from dataclasses import asdict

    from evaluation_runner import assert_thresholds

    allure.attach(
        json.dumps(
            {"averages": ragas_summary.averages(), "rows": [asdict(r) for r in ragas_summary.rows]},
            indent=2,
        ),
        name="ragas scores",
        attachment_type=allure.attachment_type.JSON,
    )
    assert_thresholds(ragas_summary)
