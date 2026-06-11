import json
import os
from pathlib import Path

import allure
import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

BASE_URL = os.environ.get(
    "KNOWLEDGE_ASSISTANT_BASE_URL",
    "https://main-knowledge-assistant.newpage.workers.dev",
)


def _load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _golden_cases(layer: str) -> list[dict]:
    return [case for case in _load_json("golden_questions.json") if case.get("layer") == layer]


@pytest.fixture(scope="session")
def base_url() -> str:
    return BASE_URL.rstrip("/")


@pytest.fixture(scope="session")
def session() -> requests.Session:
    return requests.Session()


@pytest.fixture(scope="session")
def ground_truth() -> dict:
    return _load_json("ground_truth.json")


@pytest.fixture(scope="session")
def expected_visible_documents() -> dict:
    return _load_json("expected_visible_documents.json")


def pytest_generate_tests(metafunc):
    if "api_golden_case" in metafunc.fixturenames:
        api_cases = _golden_cases("api")
        metafunc.parametrize("api_golden_case", api_cases, ids=[case["id"] for case in api_cases])

    if "ui_golden_case" in metafunc.fixturenames:
        ui_cases = _golden_cases("ui")
        metafunc.parametrize("ui_golden_case", ui_cases, ids=[case["id"] for case in ui_cases])


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


def pytest_runtest_setup(item):
    if item.get_closest_marker("api"):
        allure.dynamic.epic("API")
    elif item.get_closest_marker("ui"):
        allure.dynamic.epic("UI")
    elif item.get_closest_marker("ragas"):
        allure.dynamic.epic("RAGAS")

    if not hasattr(item, "callspec"):
        return

    params = item.callspec.params
    if "api_golden_case" in params:
        case = params["api_golden_case"]
        allure.dynamic.feature(f"{case['region']} · {case['role']}")
        allure.dynamic.story(case["id"])
        allure.dynamic.title(case["question"])
        allure.dynamic.tag("golden", case["layer"])
    elif "ui_golden_case" in params:
        case = params["ui_golden_case"]
        allure.dynamic.feature(f"{case['region']} · {case['role']}")
        allure.dynamic.story(case["id"])
        if case.get("question"):
            allure.dynamic.title(case["question"])
        allure.dynamic.tag("golden", case["layer"])
    elif "region" in params and "role" in params:
        allure.dynamic.feature("Documents endpoint")
        allure.dynamic.story(f"{params['region']} · {params['role']}")


@pytest.fixture(autouse=True)
def _ui_screenshot_on_failure(request):
    yield
    if "page" not in request.fixturenames:
        return
    rep = getattr(request.node, "rep_call", None)
    if rep is None or not rep.failed:
        return
    page = request.getfixturevalue("page")
    allure.attach(
        page.screenshot(full_page=True),
        name="screenshot",
        attachment_type=allure.attachment_type.PNG,
    )
