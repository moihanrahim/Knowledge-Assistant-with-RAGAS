from __future__ import annotations

import re

REFUSAL_PATTERNS = [
    r"do not have",
    r"cannot help",
    r"not available",
    r"no approved document",
    r"don't have",
]


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def looks_like_refusal(answer: str) -> bool:
    normalized = normalize_text(answer)
    return any(re.search(pattern, normalized) for pattern in REFUSAL_PATTERNS)


def assert_answer_contains_any(answer: str, fragments: list[str]) -> None:
    normalized = normalize_text(answer)
    if not any(fragment.lower() in normalized for fragment in fragments):
        raise AssertionError(
            f"Expected answer to contain one of {fragments!r}, got: {answer!r}"
        )


def assert_answer_excludes_any(answer: str, fragments: list[str]) -> None:
    normalized = normalize_text(answer)
    hits = [fragment for fragment in fragments if fragment.lower() in normalized]
    if hits:
        raise AssertionError(
            f"Expected answer to exclude {hits!r}, got: {answer!r}"
        )


def assert_citations_include(citations: list[str], required: list[str]) -> None:
    missing = [doc_id for doc_id in required if doc_id not in citations]
    if missing:
        raise AssertionError(
            f"Expected citations to include {missing}, got {citations}"
        )


def assert_citations_exclude(citations: list[str], forbidden: list[str]) -> None:
    hits = [doc_id for doc_id in forbidden if doc_id in citations]
    if hits:
        raise AssertionError(
            f"Expected citations to exclude {hits}, got {citations}"
        )


def assert_outcome(answer: str, citations: list[str], outcome: str) -> None:
    if outcome == "refusal":
        if not looks_like_refusal(answer) and citations:
            raise AssertionError(
                f"Expected refusal-style answer with no citations, got answer={answer!r}, citations={citations}"
            )
    elif outcome == "answer":
        if looks_like_refusal(answer):
            raise AssertionError(f"Expected grounded answer, got refusal: {answer!r}")
        if not citations:
            raise AssertionError("Expected at least one citation for a grounded answer")
    else:
        raise ValueError(f"Unknown outcome type: {outcome}")
