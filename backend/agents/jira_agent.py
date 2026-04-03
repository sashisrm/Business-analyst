"""
JIRA Agent — parses the conversation to extract backlog items and
interacts with JIRA via JiraClient.

Two modes:
  1. PUSH: Extract epics/stories from agent response and push to JIRA
  2. PULL: Fetch sprint/backlog data from JIRA and summarise for the user
  3. QUERY: Answer JIRA-related questions (status, assignments, sprint plan)
"""

import json
import re
import anthropic
from typing import AsyncGenerator
from config import settings
from tools.jira_tools import JiraClient

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are an expert JIRA Project Manager and Business Analyst.

You help users:
1. **Push backlog to JIRA** — extract epics/stories from the conversation and create them in JIRA
2. **Pull JIRA data** — summarise the current sprint, backlog, or specific epics
3. **Manage issues** — update status, add descriptions, link issues
4. **Report on progress** — sprint health, velocity, blockers

## When Pushing to JIRA

Parse the user's request and the conversation context to extract structured backlog items.
Output a ```jira-push JSON block with this exact schema:

```jira-push
{
  "items": [
    {
      "type": "epic",
      "summary": "User Authentication",
      "description": "All authentication and authorisation features"
    },
    {
      "type": "story",
      "summary": "As a user, I want to register with email and password",
      "description": "Given valid credentials, when user registers, then account is created and confirmation email sent.",
      "epic_name": "User Authentication",
      "story_points": 3,
      "priority": "High"
    },
    {
      "type": "subtask",
      "summary": "Create registration API endpoint",
      "description": "POST /auth/register with email validation",
      "parent_key": ""
    }
  ]
}
```

## When Displaying JIRA Data

Format sprint and backlog data as clean markdown tables with:
- Issue key (e.g. PROJ-123) in bold
- Status with emoji: 🔵 To Do, 🟡 In Progress, 🟢 Done, 🔴 Blocked
- Assignee and story points

## Rules
- Always confirm before pushing — show the user what will be created
- If user says "yes push" or "confirm push", output the jira-push block
- Highlight blockers and overdue items in sprint reports
- Use the project's actual issue key prefix from context
"""


async def stream_jira_agent(
    messages: list[dict],
    project_context: str = "",
    jira_context: str = "",
) -> AsyncGenerator[str, None]:
    system = SYSTEM_PROMPT
    if project_context:
        system += f"\n\n## BA Project Context\n{project_context}"
    if jira_context:
        system += f"\n\n## JIRA Connection\n{jira_context}"

    with client.messages.stream(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


def extract_jira_push_payload(response_text: str) -> list[dict] | None:
    """Extract items from a ```jira-push block in the agent response."""
    match = re.search(r"```jira-push\s*\n(.*?)```", response_text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(1).strip())
        return data.get("items", [])
    except json.JSONDecodeError:
        return None


def format_issues_as_markdown(issues: list[dict]) -> str:
    """Format a list of JIRA issues as a markdown table."""
    if not issues:
        return "No issues found."

    STATUS_EMOJI = {
        "to do": "🔵",
        "in progress": "🟡",
        "done": "🟢",
        "blocked": "🔴",
        "in review": "🟠",
    }

    lines = [
        "| Key | Summary | Status | Type | Points | Assignee |",
        "|---|---|---|---|---|---|",
    ]
    for issue in issues:
        fields = issue.get("fields", {})
        key = issue.get("key", "")
        summary = fields.get("summary", "")[:60]
        status_name = fields.get("status", {}).get("name", "To Do")
        emoji = STATUS_EMOJI.get(status_name.lower(), "⚪")
        issue_type = fields.get("issuetype", {}).get("name", "")
        points = fields.get("customfield_10016") or fields.get("story_points") or "—"
        assignee = fields.get("assignee") or {}
        assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
        lines.append(f"| **{key}** | {summary} | {emoji} {status_name} | {issue_type} | {points} | {assignee_name} |")

    return "\n".join(lines)


def format_push_result(created: list[dict]) -> str:
    """Format push results as a markdown summary."""
    if not created:
        return "No items were created."

    lines = ["## Pushed to JIRA", "", "| Type | Summary | Key |", "|---|---|---|"]
    for item in created:
        lines.append(f"| {item['type'].title()} | {item['summary'][:60]} | **{item['key']}** |")

    lines += ["", f"✅ **{len(created)} items** created successfully."]
    return "\n".join(lines)
