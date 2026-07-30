import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "action_items.db"


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                action_title TEXT NOT NULL,
                owner TEXT,
                commitment TEXT NOT NULL,
                status TEXT NOT NULL,
                reason TEXT,
                github_issue_number INTEGER,
                github_issue_url TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


init_db()


def insert_action_item(
    request_id: str,
    action_title: str,
    commitment: str,
    status: str,
    owner: str | None = None,
    reason: str | None = None,
    github_issue_number: int | None = None,
    github_issue_url: str | None = None,
) -> int:
    """Insert one action item record. github_issue_number/url stay NULL
    when no GitHub issue was created for the item."""

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO action_items (
                request_id, action_title, owner, commitment,
                status, reason, github_issue_number, github_issue_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id, action_title, owner, commitment,
                status, reason, github_issue_number, github_issue_url
            )
        )
        return cursor.lastrowid


def get_action_item(request_id: str, action_title: str) -> dict | None:
    """Look up a previously recorded action item for this request, if
    one exists. Used to make processing idempotent across re-runs."""

    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            """
            SELECT action_title, owner, commitment, status, reason,
                   github_issue_number, github_issue_url
            FROM action_items
            WHERE request_id = ? AND action_title = ?
            """,
            (request_id, action_title)
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def get_action_items(request_id: str) -> list[dict]:
    """Fetch all action item records for a request, in the order they
    were recorded."""

    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            """
            SELECT action_title, owner, commitment, status, reason,
                   github_issue_number, github_issue_url
            FROM action_items
            WHERE request_id = ?
            ORDER BY id
            """,
            (request_id,)
        )
        return [dict(row) for row in cursor.fetchall()]
