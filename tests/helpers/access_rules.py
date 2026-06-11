from __future__ import annotations

from typing import Iterable


ROLE_TO_AUDIENCE = {
    "Employee": "All Staff",
    "Engineering": "Engineering",
    "Finance": "Finance",
    "Manager": "Managers",
}

NON_APPROVED_STATES = {"Draft", "In Review", "Retired"}


def document_visible_to_user(doc: dict, region: str, role: str) -> bool:
    region_ok = doc["region"] == "Global" or doc["region"] == region
    audience_ok = doc["audience"] == "All Staff" or doc["audience"] == ROLE_TO_AUDIENCE[role]
    state_ok = doc.get("lifecycle_state") == "Approved" or doc.get("state") == "Approved"
    return region_ok and audience_ok and state_ok


def visible_doc_ids(documents: Iterable[dict], region: str, role: str) -> set[str]:
    return {
        doc["doc_id"]
        for doc in documents
        if document_visible_to_user(doc, region, role)
    }


def citation_allowed(doc_id: str, documents_by_id: dict[str, dict], region: str, role: str) -> bool:
    doc = documents_by_id.get(doc_id)
    if doc is None:
        return False
    return document_visible_to_user(doc, region, role)
