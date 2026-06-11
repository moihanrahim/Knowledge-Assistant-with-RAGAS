import json

import allure
import pytest

from tests.helpers.access_rules import NON_APPROVED_STATES, document_visible_to_user


REGIONS = ["Americas", "EMEA", "APAC"]
ROLES = ["Employee", "Engineering", "Finance", "Manager"]


def fetch_documents(session, base_url: str, region: str, role: str) -> list[dict]:
    response = session.get(
        f"{base_url}/documents",
        headers={"X-User-Region": region, "X-User-Role": role},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@pytest.mark.api
@pytest.mark.parametrize("region", REGIONS)
@pytest.mark.parametrize("role", ROLES)
def test_documents_endpoint_scopes_to_user(
    session,
    base_url,
    ground_truth,
    expected_visible_documents,
    region,
    role,
):
    with allure.step(f"GET /documents as {region} / {role}"):
        documents = fetch_documents(session, base_url, region, role)
        allure.attach(
            json.dumps([doc["doc_id"] for doc in documents], indent=2),
            name="returned doc IDs",
            attachment_type=allure.attachment_type.JSON,
        )

    returned_ids = {doc["doc_id"] for doc in documents}
    expected_ids = set(expected_visible_documents[region][role])

    with allure.step("Compare returned set to expected approved, in-scope docs"):
        assert returned_ids == expected_ids, (
            f"Documents endpoint should return only approved, in-scope docs for "
            f"{region}/{role}. Expected {sorted(expected_ids)}, got {sorted(returned_ids)}"
        )

    with allure.step("Verify each document is Approved and visible to user"):
        for doc in documents:
            source = next(item for item in ground_truth["documents"] if item["doc_id"] == doc["doc_id"])
            assert doc["state"] == "Approved"
            assert document_visible_to_user(source, region, role)


@pytest.mark.api
@pytest.mark.parametrize("region", REGIONS)
@pytest.mark.parametrize("role", ROLES)
def test_documents_endpoint_excludes_non_approved_states(
    session, base_url, region, role
):
    with allure.step(f"GET /documents as {region} / {role}"):
        documents = fetch_documents(session, base_url, region, role)

    bad_states = [doc for doc in documents if doc["state"] in NON_APPROVED_STATES]
    with allure.step("Assert no Draft, In Review, or Retired documents"):
        assert not bad_states, (
            f"Non-approved documents leaked for {region}/{role}: "
            f"{[(doc['doc_id'], doc['state']) for doc in bad_states]}"
        )
