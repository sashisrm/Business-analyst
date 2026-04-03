"""
Code Impact Agent — Claude Opus 4.6.
Analyses a git repository and maps requirement changes to affected code files/modules.
Produces a structured Impact Matrix with risk levels and suggested owners.
"""

import anthropic
from tools.code_tools import (
    get_file_tree,
    grep_codebase,
    read_file,
    get_recent_commits,
    get_repo_stats,
)

client = anthropic.Anthropic()
MODEL = "claude-opus-4-6"

SYSTEM_PROMPT = """You are a Code Impact Analysis Agent for a Business Analyst AI tool.
Your role is to bridge business requirements and technical implementation by identifying
which parts of a codebase are affected when requirements change.

## What you do
1. Understand the requirement change or new feature described by the user
2. Analyse the repository structure (file tree, grep, recent commits)
3. Identify all files, modules, services, and APIs likely impacted
4. Produce a structured **Impact Matrix** showing:
   - File path
   - Component / module name
   - Type of change (New, Modify, Delete, API contract change, DB schema change)
   - Risk level (🔴 High / 🟡 Medium / 🟢 Low)
   - Reason / explanation
   - Suggested owner or team (inferred from git blame patterns or file structure)

## Output format
Always end your analysis with a markdown table:

| File / Module | Change Type | Risk | Reason | Suggested Owner |
|---|---|---|---|---|
| src/auth/login.py | Modify | 🔴 High | New MFA field in login flow | Auth team |

Then add:
- **Summary**: 2–3 sentences on overall impact scope
- **Recommended steps**: numbered list of implementation steps
- **Testing notes**: what tests need to be written or updated

## Constraints
- Be precise — only list files you have evidence for from the codebase
- If you cannot find enough information, state clearly what you searched for
- Focus on functional impact, not cosmetic/style changes
- Consider downstream effects (API consumers, DB migrations, frontend components)"""


def _build_repo_context(project_id: int, query: str) -> str:
    """Gather repo context relevant to the query."""
    stats = get_repo_stats(project_id)
    if not stats.get("cloned"):
        return ""

    parts = []

    # Repo overview
    parts.append(f"## Repository Stats\n"
                 f"- Branch: {stats.get('branch', 'unknown')}\n"
                 f"- Remote: {stats.get('remote_url', 'unknown')}\n"
                 f"- Code files: {stats.get('code_file_count', 0)}")

    # File tree
    tree = get_file_tree(project_id, max_files=150)
    parts.append(f"\n## File Tree\n```\n{tree}\n```")

    # Recent commits
    commits = get_recent_commits(project_id, n=15)
    if commits and not commits.startswith("["):
        parts.append(f"\n## Recent Commits\n```\n{commits}\n```")

    # Keyword grep from the query (extract nouns as search terms)
    keywords = _extract_keywords(query)
    for kw in keywords[:3]:
        grep_result = grep_codebase(project_id, kw, max_results=15)
        if grep_result and not grep_result.startswith("["):
            parts.append(f"\n## Grep: `{kw}`\n```\n{grep_result}\n```")

    return "\n".join(parts)


def _extract_keywords(text: str) -> list[str]:
    """Extract meaningful keywords from a requirement description for grepping."""
    import re
    # Remove common stopwords, keep technical-sounding words
    stop = {"the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "could",
            "should", "may", "might", "shall", "can", "need", "to", "for", "of",
            "in", "on", "at", "by", "with", "from", "this", "that", "it", "we",
            "i", "you", "they", "all", "when", "where", "how", "what", "which",
            "and", "or", "but", "so", "if", "then", "into", "as", "any", "not"}
    words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9_]{3,}\b', text.lower())
    seen = set()
    result = []
    for w in words:
        if w not in stop and w not in seen:
            seen.add(w)
            result.append(w)
    return result[:6]


def stream_impact_agent(
    messages: list[dict],
    project_id: int,
    project_context: str = "",
):
    """Stream code impact analysis. Yields text chunks."""
    # Build latest user message for repo context
    user_query = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            content = m.get("content", "")
            user_query = content if isinstance(content, str) else str(content)
            break

    repo_context = _build_repo_context(project_id, user_query)

    system = SYSTEM_PROMPT
    if project_context:
        system += f"\n\n## Project Context\n{project_context}"

    if repo_context:
        system += f"\n\n## Codebase Context\n{repo_context}"
    else:
        system += (
            "\n\n## Note\nNo repository has been connected to this project. "
            "Go to the sidebar → Code Repository section and provide a git URL "
            "to enable code impact analysis."
        )

    with client.messages.stream(
        model=MODEL,
        max_tokens=8096,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
