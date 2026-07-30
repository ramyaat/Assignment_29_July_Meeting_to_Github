from agent import agent
from db import get_action_items
from mailer import send_email

request_id = "meeting-request-001"

meeting_transcript = """
Project: Food Delivery Application

Rahul: The login button is still failing on Safari.
Aman: I will fix the Safari login problem.

Riya: We should perhaps add dark mode sometime.

Sameer: I will test the failed-payment flow.

Rahul: Aman can also improve the navbar if he gets time.
Aman: Let us finish the login issue first.
"""

COLUMNS = [
    ("action_title", "Action Item"),
    ("owner", "Owner"),
    ("commitment", "Commitment"),
    ("status", "Status"),
    ("github_issue_url", "GitHub URL"),
]


def render_table(rows: list[dict]) -> str:
    def cell(row: dict, key: str) -> str:
        value = row.get(key)
        return str(value) if value is not None else "-"

    widths = [
        max(len(header), *(len(cell(row, key)) for row in rows))
        if rows else len(header)
        for key, header in COLUMNS
    ]

    def render_row(values: list[str]) -> str:
        return " | ".join(value.ljust(width) for value, width in zip(values, widths))

    lines = [
        render_row([header for _, header in COLUMNS]),
        render_row(["-" * width for width in widths]),
    ]

    for row in rows:
        lines.append(render_row([cell(row, key) for key, _ in COLUMNS]))

    return "\n".join(lines)


if __name__ == "__main__":
    print(f"[main] Starting agent run (request_id={request_id})")

    agent.invoke({"request_id": request_id, "conversation": meeting_transcript})

    print("[main] Agent run complete.\n")

    action_items = get_action_items(request_id)
    table = render_table(action_items)
    print(table)

    send_email(table)
