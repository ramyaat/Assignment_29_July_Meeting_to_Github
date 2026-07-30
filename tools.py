from typing import Literal

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from github import create_issue_on_github
from db import get_action_item, insert_action_item


def update_db(
    request_id: str,
    action_title: str,
    commitment: str,
    status: str,
    owner: str | None = None,
    reason: str | None = None,
    github_issue_number: int | None = None,
    github_issue_url: str | None = None,
) -> int:
    """
    Record one action item's outcome in the database. Internal helper
    used by create_github_issue - not exposed to the LLM, so it never
    has to be called in a separate, correlated tool call.
    """

    print(
        f"[tool:update_db] Recording '{action_title}' "
        f"(commitment={commitment}, status={status})"
    )

    row_id = insert_action_item(
        request_id=request_id,
        action_title=action_title,
        commitment=commitment,
        status=status,
        owner=owner,
        reason=reason,
        github_issue_number=github_issue_number,
        github_issue_url=github_issue_url,
    )

    print(f"[tool:update_db] Saved as row {row_id}")

    return row_id


class GitHubIssueInput(BaseModel):

    request_id: str = Field(
        description=(
            "Stable ID supplied by Python. "
            "The LLM must not invent or change it."
        )
    )

    title: str = Field(
        min_length=5,
        description="Short GitHub issue title"
    )

    description: str = Field(
        min_length=10,
        description="Clear explanation of the task"
    )

    owner: str | None = Field(
        default=None,
        description="Person responsible for the task"
    )

    commitment: Literal[
        "confirmed",
        "tentative",
        "suggestion"
    ]

    evidence: str = Field(
        description="Transcript statement supporting the task"
    )

@tool(args_schema=GitHubIssueInput)
def create_github_issue(
    request_id: str,
    title: str,
    description: str,
    commitment: str,
    evidence: str,
    owner: str | None = None
) -> dict:
    """
    Record one meeting action item. If commitment is "confirmed", this
    creates a GitHub issue for it; otherwise no issue is attempted.
    Either way, the outcome is recorded in the database in the same
    call - call this tool exactly once per action item.
    """

    existing = get_action_item(request_id, title)
    if existing is not None:
        print(
            f"[tool:create_github_issue] '{title}' already recorded for "
            f"request_id={request_id} (status={existing['status']}); skipping."
        )
        return {
            "request_id": request_id,
            "title": title,
            "status": "already_recorded",
            **existing,
        }

    if commitment != "confirmed":
        print(
            f"[tool:create_github_issue] Skipping '{title}' "
            f"(commitment={commitment}, not confirmed)"
        )
        reason = f"Action is {commitment}, not confirmed"
        row_id = update_db(
            request_id=request_id,
            action_title=title,
            commitment=commitment,
            status="skipped",
            owner=owner,
            reason=reason,
        )
        return {
            "request_id": request_id,
            "title": title,
            "db_row_id": row_id,
            "status": "skipped",
            "reason": reason
        }

    print(f"[tool:create_github_issue] Creating issue for '{title}'...")

    issue_body = f"""
                    ## Description

                    {description}

                    ## Owner

                    {owner or "Unassigned"}

                    ## Meeting evidence

                    > {evidence}

                    ## Request ID

                    `{request_id}`
                """.strip()

    github_result = create_issue_on_github(
        title=title,
        body=issue_body
    )

    if github_result.get("status") == "created":
        print(
            f"[tool:create_github_issue] Issue #{github_result['issue_number']} "
            f"created: {github_result['issue_url']}"
        )
    else:
        print(
            f"[tool:create_github_issue] Failed to create issue for "
            f"'{title}': {github_result.get('reason')}"
        )

    row_id = update_db(
        request_id=request_id,
        action_title=title,
        commitment=commitment,
        status=github_result.get("status", "failed"),
        owner=owner,
        reason=github_result.get("reason"),
        github_issue_number=github_result.get("issue_number"),
        github_issue_url=github_result.get("issue_url"),
    )

    return {
        "request_id": request_id,
        "title": title,
        "db_row_id": row_id,
        **github_result
    }
