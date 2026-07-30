import os

from dotenv import load_dotenv
import requests

load_dotenv()

def create_issue_on_github(title: str, body: str) -> dict:
    """Create one issue in the configured GitHub repository."""

    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
    GITHUB_OWNER = os.getenv("GITHUB_OWNER")
    GITHUB_REPO = os.getenv("GITHUB_REPO")

    GITHUB_HEADERS = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    issue_url = (
        f"https://api.github.com/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/issues"
    )

    print(f"[github] POST {issue_url} (title={title!r})")

    try:
        response = requests.post(
            issue_url,
            headers=GITHUB_HEADERS,
            json={"title": title, "body": body},
            timeout=20
        )
    except requests.RequestException as error:
        print(f"[github] Request failed: {error}")
        return {
            "status": "failed",
            "reason": str(error)
        }

    if response.status_code != 201:
        print(f"[github] GitHub API returned {response.status_code}")
        return {
            "status": "failed",
            "status_code": response.status_code,
            "reason": response.json().get(
                "message",
                "Unknown GitHub error"
            )
        }

    issue = response.json()

    print(f"[github] Issue #{issue['number']} created")

    return {
        "status": "created",
        "issue_number": issue["number"],
        "issue_url": issue["html_url"]
    }