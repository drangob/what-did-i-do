#!/usr/bin/env python3
from datetime import datetime, timedelta, UTC
import os

from github import Github, Auth

TXT_PATH = "my_prs_last_year.txt"
LOOKBACK_DAYS = 365


def main() -> None:
    token = os.environ["GH_TOKEN"]
    client = Github(auth=Auth.Token(token))

    me = client.get_user().login
    cutoff = (datetime.now(UTC) - timedelta(days=LOOKBACK_DAYS)).date()
    query = f"author:{me} is:pr created:>={cutoff.isoformat()}"

    with open(TXT_PATH, "w", encoding="utf-8") as handle:
        for issue in client.search_issues(query=query, sort="created", order="desc"):
            pr = issue.as_pull_request()
            body = (pr.body or "").strip()
            
            fields = [
                f"Number: #{pr.number}",
                f"Title: {pr.title}",
                f"URL: {pr.html_url}",
                f"Created At: {pr.created_at.isoformat()}",
                f"Updated At: {pr.updated_at.isoformat()}",
            ]
            handle.write("\n".join(fields))
            if body:
                handle.write(f"\n\n{body}")
            handle.write("\n\n---\n\n")


if __name__ == "__main__":
    main()
