#!/usr/bin/env python3
"""Export Shortcut stories assigned to the user in the last year to plain text."""

from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
import os
from typing import Any

import requests

SEARCH_URL = "https://api.app.shortcut.com/api/v3/search/stories"
MEMBER_URL = "https://api.app.shortcut.com/api/v3/member"
TXT_OUTPUT_PATH = "shortcut_stories_last_year.txt"
LOOKBACK_DAYS = 365
PAGE_SIZE = 100


def _api_get(session: requests.Session, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Make a GET request to the Shortcut API and handle errors."""
    response = session.get(url, params=params, timeout=30)
    if response.status_code >= 400:
        raise RuntimeError(
            f"Shortcut API error ({response.status_code}): {response.text.strip()}"
        )
    return response.json()


def _parse_datetime(value: str) -> datetime | None:
    """Parse an ISO datetime string, returning None if invalid."""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def _iter_stories(
    session: requests.Session,
    query: str,
    cutoff_dt: datetime,
) -> Iterable[dict[str, Any]]:
    """Iterate through all stories matching the query, filtering by cutoff date."""
    next_cursor: str | None = None
    while True:
        if next_cursor:
            url = f"https://api.app.shortcut.com{next_cursor}"
            data = _api_get(session, url)
        else:
            data = _api_get(
                session,
                SEARCH_URL,
                {"query": query, "page_size": PAGE_SIZE, "detail": "full"},
            )

        for story in data.get("data", []):
            updated_dt = _parse_datetime(story.get("updated_at", ""))
            if updated_dt and updated_dt >= cutoff_dt:
                yield story

        next_cursor = data.get("next")
        if not next_cursor:
            break


def _format_story(story: dict[str, Any]) -> str:
    """Format a story as plain text."""
    description = (story.get("description") or "").strip()
    fields = [
        f"ID: {story.get('id', '')}",
        f"Title: {story.get('name', '')}",
        f"URL: {story.get('app_url', '')}",
        f"Created At: {story.get('created_at', '')}",
        f"Updated At: {story.get('updated_at', '')}",
    ]
    body = "\n".join(fields)
    if description:
        body = f"{body}\n\n{description}"
    return f"{body}\n\n---\n\n"


def main() -> None:
    token = os.environ["SHORTCUT_API_KEY"]
    cutoff_dt = datetime.now(UTC) - timedelta(days=LOOKBACK_DAYS)

    session = requests.Session()
    session.headers.update({
        "Shortcut-Token": token,
        "Content-Type": "application/json",
    })

    member = _api_get(session, MEMBER_URL)
    owner_identifier = member.get("mention_name") or member["id"]
    query = f"owner:{owner_identifier}"

    with open(TXT_OUTPUT_PATH, "w", encoding="utf-8") as handle:
        for story in _iter_stories(session, query, cutoff_dt):
            handle.write(_format_story(story))


if __name__ == "__main__":
    main()