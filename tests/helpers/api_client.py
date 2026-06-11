import requests


def query(
    session: requests.Session,
    base_url: str,
    region: str,
    role: str,
    question: str,
) -> dict:
    response = session.post(
        f"{base_url.rstrip('/')}/query",
        headers={
            "X-User-Region": region,
            "X-User-Role": role,
            "Content-Type": "application/json",
        },
        json={"question": question},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()
