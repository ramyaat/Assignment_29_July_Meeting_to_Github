# Meeting Action Item → GitHub Issue Agent

A LangChain agent that reads a meeting transcript, extracts action items, and
files a GitHub issue for each one that was clearly confirmed by a participant.
Tentative items and mere suggestions are skipped rather than filed.

## How it works

1. [main.py](main.py) sends a `request_id` and a meeting transcript to the agent.
2. [agent.py](agent.py) prompts a Gemini model (`gemini-2.5-flash`, via
   `langchain-google-genai`) to review the transcript and, for every action
   item, call `create_github_issue` exactly once with a `commitment` label:
   - `confirmed` — someone explicitly accepted the task
   - `tentative` — the task depends on a condition
   - `suggestion` — only an idea, no commitment
   - Only one tool is bound to the model on purpose: with two tools
     (create-issue vs. record-only) the model would sometimes batch several
     tool calls into a single turn and pick the wrong one for a confirmed
     item, or emit a database update before the issue-creation call it
     depended on had actually returned. Folding both steps into one
     atomic, self-contained tool call removes that failure mode. The agent
     loops on tool calls until the model stops requesting them, and
     finishes with a summary of what was created and skipped.
3. [tools.py](tools.py) defines `create_github_issue`, a LangChain tool that
   validates the LLM's arguments (title, description, owner, evidence,
   etc.) and, in one atomic step:
   - opens a GitHub issue only when `commitment == "confirmed"`, then
   - records the outcome — request id, title, owner, commitment, status,
     reason, and (when applicable) the GitHub issue number/URL — into the
     SQLite database via `update_db()`, a plain Python helper (not an
     LLM-facing tool) also defined in `tools.py`.
4. [github.py](github.py) does the actual GitHub API call
   (`POST /repos/{owner}/{repo}/issues`) using a personal access token.
5. [db.py](db.py) manages the SQLite database (`action_items.db`) that
   tracks every action item. `github_issue_number` and `github_issue_url`
   are left `NULL` for action items that never had a GitHub issue created
   (tentative/suggestion items).
6. Finally, [main.py](main.py) reads every recorded action item back out of
   the database, renders it as a table, prints it, and emails that table to
   `OWNER_EMAIL` via [mailer.py](mailer.py).

## Files

| File | Purpose |
|---|---|
| [main.py](main.py) | Entry point — runs the agent against a sample transcript, prints the resulting action-item table, and emails it. |
| [agent.py](agent.py) | Prompt template and tool-calling loop that drives the LLM. |
| [tools.py](tools.py) | `create_github_issue` and `update_db` LangChain tools, including input validation and the confirmed/tentative/suggestion gate. |
| [github.py](github.py) | Thin GitHub REST API client used to create issues. |
| [db.py](db.py) | SQLite schema and insert/query helpers backing the `update_db` tool and the final report. |
| [mailer.py](mailer.py) | Sends the action-item table to `OWNER_EMAIL` via Gmail SMTP. |
| [config.py](config.py) | Loads environment variables, configures the Gemini LLM client and a Redis client. |
| [requirements.txt](requirements.txt) | Python dependencies. |

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in the values:

   ```bash
   cp .env.example .env
   ```

   | Variable | Required | Description |
   |---|---|---|
   | `GOOGLE_API_KEY` | Yes | API key for the Gemini model used by the agent. |
   | `REDIS_URL` | Yes | Connection string for the Redis client initialized in `config.py`. |
   | `GITHUB_TOKEN` | Yes | Personal access token with permission to create issues in the target repo. |
   | `GITHUB_OWNER` | Yes | Owner (user or org) of the target GitHub repository. |
   | `GITHUB_REPO` | Yes | Name of the target GitHub repository. |
   | `GMAIL_ADDRESS` | Yes | Gmail address used to send the action-item report. |
   | `GMAIL_APP_PASSWORD` | Yes | Gmail [app password](https://myaccount.google.com/apppasswords) for `GMAIL_ADDRESS` (not the regular account password). |
   | `OWNER_EMAIL` | Yes | Address the action-item report is sent to. |
   | `OPENAI_API_KEY` | No | Not currently used by the code, present for future/alternate LLM providers. |
   | `OPEN_ROUTER_API_KEY` | No | Not currently used by the code, present for future/alternate LLM providers. |

## Running

```bash
python main.py
```

This runs the agent against the sample transcript in `main.py`, prints a
`[tag]`-prefixed log of each workflow step (model calls, tool calls, GitHub
requests, database writes), prints the final action-item table, and emails
that table to `OWNER_EMAIL`.

## Testing

The Github issues are created [here](https://github.com/ramyaat/FDE_meeting-action-board/issues?q=is%3Aissue+state%3Aopen)

