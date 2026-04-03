"""
JIRA REST API v3 tools — create, update, search, and sync issues.
All methods are synchronous (called from within async agents via run_in_executor or directly).
"""

import httpx
import base64
from typing import Optional


class JiraClient:
    """Thin wrapper around the JIRA Cloud REST API v3."""

    def __init__(self, base_url: str, email: str, api_token: str, project_key: str):
        self.base_url = base_url.rstrip("/")
        self.project_key = project_key
        credentials = base64.b64encode(f"{email}:{api_token}".encode()).decode()
        self.headers = {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _api(self, path: str) -> str:
        return f"{self.base_url}/rest/api/3{path}"

    # ------------------------------------------------------------------
    # Project info
    # ------------------------------------------------------------------

    def get_project(self) -> dict:
        with httpx.Client(timeout=15) as client:
            r = client.get(self._api(f"/project/{self.project_key}"), headers=self.headers)
            r.raise_for_status()
            return r.json()

    def get_issue_types(self) -> list[dict]:
        with httpx.Client(timeout=15) as client:
            r = client.get(self._api(f"/issuetype/project?projectId={self.project_key}"), headers=self.headers)
            if r.status_code == 404:
                # Fallback: get from project meta
                r2 = client.get(
                    self._api(f"/issue/createmeta?projectKeys={self.project_key}&expand=projects.issuetypes"),
                    headers=self.headers,
                )
                r2.raise_for_status()
                data = r2.json()
                projects = data.get("projects", [])
                return projects[0].get("issuetypes", []) if projects else []
            r.raise_for_status()
            return r.json()

    # ------------------------------------------------------------------
    # Issue creation
    # ------------------------------------------------------------------

    def _adf_doc(self, text: str) -> dict:
        """Convert plain text to Atlassian Document Format (ADF)."""
        return {
            "version": 1,
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": text}],
                }
            ],
        }

    def create_epic(self, summary: str, description: str = "", labels: list[str] | None = None) -> dict:
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": summary,
                "description": self._adf_doc(description) if description else self._adf_doc(summary),
                "issuetype": {"name": "Epic"},
                **({"labels": labels} if labels else {}),
            }
        }
        with httpx.Client(timeout=15) as client:
            r = client.post(self._api("/issue"), json=payload, headers=self.headers)
            r.raise_for_status()
            return r.json()

    def create_story(
        self,
        summary: str,
        description: str = "",
        epic_key: Optional[str] = None,
        story_points: Optional[int] = None,
        priority: str = "Medium",
        labels: list[str] | None = None,
    ) -> dict:
        fields: dict = {
            "project": {"key": self.project_key},
            "summary": summary,
            "description": self._adf_doc(description) if description else self._adf_doc(summary),
            "issuetype": {"name": "Story"},
            "priority": {"name": priority},
        }
        if epic_key:
            fields["customfield_10014"] = epic_key  # Epic Link (standard field)
        if story_points is not None:
            fields["story_points"] = story_points
            fields["customfield_10016"] = story_points  # Story Points custom field
        if labels:
            fields["labels"] = labels

        with httpx.Client(timeout=15) as client:
            r = client.post(self._api("/issue"), json={"fields": fields}, headers=self.headers)
            r.raise_for_status()
            return r.json()

    def create_subtask(self, summary: str, parent_key: str, description: str = "") -> dict:
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": summary,
                "description": self._adf_doc(description) if description else self._adf_doc(summary),
                "issuetype": {"name": "Sub-task"},
                "parent": {"key": parent_key},
            }
        }
        with httpx.Client(timeout=15) as client:
            r = client.post(self._api("/issue"), json=payload, headers=self.headers)
            r.raise_for_status()
            return r.json()

    def create_task(self, summary: str, description: str = "", priority: str = "Medium") -> dict:
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": summary,
                "description": self._adf_doc(description) if description else self._adf_doc(summary),
                "issuetype": {"name": "Task"},
                "priority": {"name": priority},
            }
        }
        with httpx.Client(timeout=15) as client:
            r = client.post(self._api("/issue"), json=payload, headers=self.headers)
            r.raise_for_status()
            return r.json()

    # ------------------------------------------------------------------
    # Search & read
    # ------------------------------------------------------------------

    def search_issues(self, jql: str, max_results: int = 50) -> list[dict]:
        payload = {
            "jql": jql,
            "maxResults": max_results,
            "fields": ["summary", "status", "issuetype", "priority", "assignee", "story_points",
                       "customfield_10016", "customfield_10014", "description"],
        }
        with httpx.Client(timeout=20) as client:
            r = client.post(self._api("/issue/search"), json=payload, headers=self.headers)
            r.raise_for_status()
            return r.json().get("issues", [])

    def get_backlog(self) -> list[dict]:
        return self.search_issues(
            f'project = "{self.project_key}" AND sprint is EMPTY ORDER BY created DESC'
        )

    def get_active_sprint_issues(self) -> list[dict]:
        return self.search_issues(
            f'project = "{self.project_key}" AND sprint in openSprints() ORDER BY status ASC'
        )

    def get_epics(self) -> list[dict]:
        return self.search_issues(
            f'project = "{self.project_key}" AND issuetype = Epic ORDER BY created DESC'
        )

    def get_issue(self, issue_key: str) -> dict:
        with httpx.Client(timeout=15) as client:
            r = client.get(self._api(f"/issue/{issue_key}"), headers=self.headers)
            r.raise_for_status()
            return r.json()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update_issue(self, issue_key: str, summary: Optional[str] = None,
                     status_transition: Optional[str] = None) -> dict:
        if summary:
            payload = {"fields": {"summary": summary}}
            with httpx.Client(timeout=15) as client:
                r = client.put(self._api(f"/issue/{issue_key}"), json=payload, headers=self.headers)
                r.raise_for_status()

        if status_transition:
            # Get available transitions first
            with httpx.Client(timeout=15) as client:
                tr = client.get(self._api(f"/issue/{issue_key}/transitions"), headers=self.headers)
                tr.raise_for_status()
                transitions = tr.json().get("transitions", [])
                match = next(
                    (t for t in transitions if status_transition.lower() in t["name"].lower()), None
                )
                if match:
                    r2 = client.post(
                        self._api(f"/issue/{issue_key}/transitions"),
                        json={"transition": {"id": match["id"]}},
                        headers=self.headers,
                    )
                    r2.raise_for_status()

        return {"updated": issue_key}

    # ------------------------------------------------------------------
    # Bulk push (used by JIRA Agent)
    # ------------------------------------------------------------------

    def push_backlog(self, items: list[dict]) -> list[dict]:
        """
        Push a list of backlog items.
        Each item: {type: epic|story|task|subtask, summary, description, epic_key?, parent_key?, story_points?, priority?}
        Returns list of created issue keys.
        """
        created = []
        epic_map: dict[str, str] = {}  # local epic name → JIRA key

        for item in items:
            itype = item.get("type", "story").lower()
            summary = item.get("summary", "")
            description = item.get("description", "")
            priority = item.get("priority", "Medium")

            if itype == "epic":
                result = self.create_epic(summary, description)
                key = result.get("key", "")
                epic_map[summary] = key
                created.append({"type": "epic", "summary": summary, "key": key})

            elif itype == "story":
                epic_name = item.get("epic_name", "")
                epic_key = epic_map.get(epic_name) or item.get("epic_key")
                sp = item.get("story_points")
                result = self.create_story(summary, description, epic_key, sp, priority)
                created.append({"type": "story", "summary": summary, "key": result.get("key", "")})

            elif itype == "subtask":
                parent_key = item.get("parent_key", "")
                result = self.create_subtask(summary, parent_key, description)
                created.append({"type": "subtask", "summary": summary, "key": result.get("key", "")})

            elif itype == "task":
                result = self.create_task(summary, description, priority)
                created.append({"type": "task", "summary": summary, "key": result.get("key", "")})

        return created

    # ------------------------------------------------------------------
    # Connection test
    # ------------------------------------------------------------------

    def test_connection(self) -> dict:
        try:
            project = self.get_project()
            return {
                "connected": True,
                "project_name": project.get("name", ""),
                "project_key": self.project_key,
                "project_type": project.get("projectTypeKey", ""),
            }
        except httpx.HTTPStatusError as e:
            return {"connected": False, "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}"}
        except Exception as e:
            return {"connected": False, "error": str(e)}
