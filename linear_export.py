#!/usr/bin/env python3
"""Export the user's Linear issues from the last six months to plain text."""

from collections.abc import Iterable
from datetime import datetime, timedelta, UTC
import os
from typing import Any

import requests

LINEAR_API_URL = "https://api.linear.app/graphql"
TXT_OUTPUT_PATH = "linear_tickets_last_year.txt"
LOOKBACK_DAYS = 365


def _post(
    session: requests.Session, query: str, variables: dict[str, Any] | None = None
) -> dict[str, Any]:
    response = session.post(
        LINEAR_API_URL, json={"query": query, "variables": variables or {}}
    )
    payload = response.json()
    if response.status_code >= 400:
        message = payload.get("errors") if isinstance(payload, dict) else payload
        raise RuntimeError(f"Linear API error ({response.status_code}): {message}")
    if payload.get("errors"):
        raise RuntimeError(payload["errors"][0].get("message", "Linear GraphQL error"))
    return payload["data"]


def _fetch_issues(
    session: requests.Session, cutoff_iso: str
) -> Iterable[dict[str, Any]]:
    query = """
    query AssignedIssues($after: String, $cutoff: DateTimeOrDuration!) {
      viewer {
        assignedIssues(
          first: 50
          after: $after
          filter: { updatedAt: { gte: $cutoff } }
        ) {
          nodes {
            identifier
            title
            description
            url
            createdAt
            updatedAt
          }
          pageInfo {
            hasNextPage
            endCursor
          }
        }
      }
    }
    """

    after: str | None = None
    while True:
        data = _post(
            session,
            query,
            {"after": after, "cutoff": cutoff_iso},
        )
        issues = data["viewer"]["assignedIssues"]
        yield from issues["nodes"]

        if not issues["pageInfo"]["hasNextPage"]:
            break
        after = issues["pageInfo"]["endCursor"]


def main() -> None:
    token = os.environ["LINEAR_API_KEY"]
    cutoff_dt = datetime.now(UTC) - timedelta(days=LOOKBACK_DAYS)
    cutoff_iso = cutoff_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    session = requests.Session()
    session.headers.update({
        "Authorization": token,
        "Content-Type": "application/json",
    })

    with open(TXT_OUTPUT_PATH, "w", encoding="utf-8") as handle:
        for issue in _fetch_issues(session, cutoff_iso):
            description = (issue.get("description") or "").strip()
            fields = [
                f"Identifier: {issue.get('identifier', '')}",
                f"Title: {issue.get('title', '')}",
                f"URL: {issue.get('url', '')}",
                f"Created At: {issue.get('createdAt', '')}",
                f"Updated At: {issue.get('updatedAt', '')}",
            ]
            handle.write("\n".join(fields))
            if description:
                handle.write(f"\n\n{description}")
            handle.write("\n\n---\n\n")


if __name__ == "__main__":
    main()
