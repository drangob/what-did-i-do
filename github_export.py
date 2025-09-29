#!/usr/bin/env python3
from datetime import datetime, timedelta, UTC
import os

from github import Github

TXT_PATH = "my_prs_last_year.txt"
LOOKBACK_DAYS = 365


def _format_entry(title: str, body: str) -> str:
    clean_body = body.strip()
    return f"Title: {title}\n\n{clean_body}\n\n---\n\n"


def main() -> None:
    token = os.environ["GH_TOKEN"]
    client = Github(token)

    me = client.get_user().login
    cutoff = (datetime.now(UTC) - timedelta(days=LOOKBACK_DAYS)).date()
    query = f"author:{me} is:pr created:>={cutoff.isoformat()}"

    with open(TXT_PATH, "w", encoding="utf-8") as handle:
        for issue in client.search_issues(query=query, sort="created", order="desc"):
            pr = issue.as_pull_request()
            body = pr.body or ""
            handle.write(_format_entry(pr.title, body))


if __name__ == "__main__":
    main()
