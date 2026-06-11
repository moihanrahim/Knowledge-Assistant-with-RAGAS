import os
import re

import allure
import pytest
from playwright.sync_api import Page, expect

BASE_URL = os.environ.get(
    "KNOWLEDGE_ASSISTANT_BASE_URL",
    "https://main-knowledge-assistant.newpage.workers.dev",
).rstrip("/")


def select_user_context(page: Page, region: str, role: str) -> None:
    page.get_by_test_id("region").select_option(region)
    page.get_by_test_id("role").select_option(role)


def visible_doc_ids(page: Page) -> set[str]:
    return {
        node.get_attribute("data-doc-id")
        for node in page.get_by_test_id("doc").all()
        if node.get_attribute("data-doc-id")
    }


def ask_question(page: Page, question: str) -> None:
    page.get_by_test_id("question").fill(question)
    page.get_by_test_id("ask").click()


@pytest.fixture
def app_page(page: Page):
    with allure.step(f"Open {BASE_URL}"):
        page.goto(BASE_URL)
    yield page


@pytest.mark.ui
def test_ui_golden_case(app_page: Page, ui_golden_case):
    page = app_page
    case = ui_golden_case
    expect_data = case["expect"]

    with allure.step(f"Select {case['region']} / {case['role']}"):
        select_user_context(page, case["region"], case["role"])
        page.wait_for_timeout(500)

    if case.get("question"):
        with allure.step(f"Ask: {case['question']}"):
            ask_question(page, case["question"])
            answer = page.get_by_test_id("answer")
            expect(answer).not_to_contain_text("Thinking...", timeout=10000)

        if "answer_must_contain_any" in expect_data:
            with allure.step("Verify answer text"):
                pattern = "|".join(re.escape(fragment) for fragment in expect_data["answer_must_contain_any"])
                expect(answer).to_contain_text(re.compile(pattern, re.IGNORECASE))

        if "citation_visible" in expect_data:
            with allure.step(f"Verify citation {expect_data['citation_visible']} visible"):
                expect(page.get_by_test_id("citation").filter(has_text=expect_data["citation_visible"])).to_be_visible()

    visible = visible_doc_ids(page)
    allure.attach(
        "\n".join(sorted(visible)),
        name="visible documents in panel",
        attachment_type=allure.attachment_type.TEXT,
    )

    if "visible_doc_ids" in expect_data:
        with allure.step("Check expected documents are visible"):
            for doc_id in expect_data["visible_doc_ids"]:
                assert doc_id in visible, f"Expected {doc_id} in documents panel, visible={sorted(visible)}"

    if "hidden_doc_ids" in expect_data:
        with allure.step("Check forbidden documents are hidden"):
            leaked = [doc_id for doc_id in expect_data["hidden_doc_ids"] if doc_id in visible]
            assert not leaked, f"Documents panel leaked forbidden docs: {leaked}"


@pytest.mark.ui
def test_documents_panel_updates_when_context_changes(app_page: Page):
    page = app_page

    with allure.step("Americas Employee context"):
        select_user_context(page, "Americas", "Employee")
        page.wait_for_timeout(300)
        americas_docs = visible_doc_ids(page)
        assert "D-001" in americas_docs
        assert "D-006" not in americas_docs

    with allure.step("Switch to Americas Engineering"):
        select_user_context(page, "Americas", "Engineering")
        page.wait_for_timeout(300)
        engineering_docs = visible_doc_ids(page)
        assert "D-006" in engineering_docs
        assert engineering_docs != americas_docs
