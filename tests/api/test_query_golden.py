import json

import allure
import pytest

from tests.helpers.api_client import query
from tests.helpers.assertions import (
    assert_answer_contains_any,
    assert_answer_excludes_any,
    assert_citations_exclude,
    assert_citations_include,
    assert_outcome,
)
from tests.helpers.access_rules import citation_allowed


@pytest.mark.api
def test_query_golden_case(session, base_url, ground_truth, api_golden_case):
    documents_by_id = {doc["doc_id"]: doc for doc in ground_truth["documents"]}
    case = api_golden_case
    expect = case["expect"]

    with allure.step(f"POST /query as {case['region']} / {case['role']}"):
        payload = query(session, base_url, case["region"], case["role"], case["question"])
        allure.attach(
            json.dumps(payload, indent=2),
            name="query response",
            attachment_type=allure.attachment_type.JSON,
        )

    answer = payload.get("answer", "")
    citations = payload.get("citations", [])

    with allure.step(f"Assert outcome: {expect['outcome']}"):
        assert_outcome(answer, citations, expect["outcome"])

    if "citations_must_include" in expect:
        with allure.step("Check required citations"):
            assert_citations_include(citations, expect["citations_must_include"])

    if "citations_must_not_include" in expect:
        with allure.step("Check forbidden citations"):
            assert_citations_exclude(citations, expect["citations_must_not_include"])

    if "answer_must_contain_any" in expect:
        with allure.step("Check answer contains expected facts"):
            assert_answer_contains_any(answer, expect["answer_must_contain_any"])

    if "answer_must_not_contain_any" in expect:
        with allure.step("Check answer excludes forbidden facts"):
            assert_answer_excludes_any(answer, expect["answer_must_not_contain_any"])

    with allure.step("Verify all citations are approved and in scope"):
        for doc_id in citations:
            assert citation_allowed(
                doc_id,
                documents_by_id,
                case["region"],
                case["role"],
            ), (
                f"Citation {doc_id} is not approved/in-scope for "
                f"{case['region']}/{case['role']}"
            )
