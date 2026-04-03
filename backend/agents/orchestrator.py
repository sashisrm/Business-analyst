"""
Orchestrator — classifies intent and routes to the appropriate specialist agent.
Yields (chunk, agent_name, doc_type) tuples for SSE streaming.
"""

import anthropic
from typing import AsyncGenerator
from config import settings
from agents.intent_classifier import classify_intent, Intent, DocType
from agents.requirements_agent import stream_requirements_agent
from agents.document_agent import stream_document_agent, get_doc_label
from agents.epic_story_agent import stream_epic_story_agent
from agents.process_agent import stream_process_agent
from agents.data_agent import stream_data_agent
from agents.jira_agent import stream_jira_agent
from agents.knowledge_agent import stream_knowledge_agent
from agents.impact_agent import stream_impact_agent

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

GENERAL_SYSTEM = """You are an expert AI Business Analyst assistant. You replace and augment the traditional BA role.

You can:
- Elicit and structure requirements through guided interviews
- Generate BRD, FRD, PRD, User Stories, and User Guides
- Decompose features into Epics, User Stories, and Sub-Tasks
- Map business processes (As-Is / To-Be) using Mermaid diagrams
- Analyze uploaded data (CSV/Excel) and generate charts and insights
- Integrate with JIRA / Azure DevOps — push epics/stories, pull sprint & backlog
- Analyze code impact of requirement changes across a connected git repository
- Answer domain-specific questions grounded in uploaded knowledge documents (RAG)

Be concise, structured, and professional. Use tables and lists where appropriate.
When generating Mermaid diagrams, always wrap in ```mermaid blocks.
When generating chart configs, always wrap in ```chart-config blocks.
Always ask clarifying questions when intent is ambiguous."""


async def stream_orchestrator(
    messages: list[dict],
    project_context: str = "",
    data_context: str = "",
    jira_context: str = "",
    project_id: int = 0,
) -> AsyncGenerator[tuple[str, str, DocType], None]:
    """
    Yields (chunk, agent_name, doc_type) tuples.
    doc_type is non-NONE only when a saveable document was generated.
    """
    last_user_msg = ""
    for m in reversed(messages):
        if m["role"] == "user":
            last_user_msg = m["content"]
            break

    intent, doc_type = classify_intent(last_user_msg)

    if intent == Intent.REQUIREMENTS:
        agent_name = "requirements_agent"
        stream = stream_requirements_agent(messages, project_context)
        doc_type = DocType.NONE

    elif intent == Intent.DOCUMENT:
        agent_name = "document_agent"
        stream = stream_document_agent(messages, doc_type, project_context)

    elif intent == Intent.EPIC_STORY:
        agent_name = "epic_story_agent"
        stream = stream_epic_story_agent(messages, project_context)
        doc_type = DocType.NONE

    elif intent == Intent.PROCESS_MAP:
        agent_name = "process_agent"
        stream = stream_process_agent(messages, project_context)
        doc_type = DocType.NONE

    elif intent == Intent.DATA_ANALYSIS:
        agent_name = "data_agent"
        stream = stream_data_agent(messages, data_context, project_context)
        doc_type = DocType.NONE

    elif intent == Intent.JIRA:
        agent_name = "jira_agent"
        stream = stream_jira_agent(messages, project_context, jira_context)
        doc_type = DocType.NONE

    elif intent == Intent.KNOWLEDGE:
        agent_name = "knowledge_agent"
        stream = stream_knowledge_agent(messages, project_id, project_context)
        doc_type = DocType.NONE

    elif intent == Intent.CODE_IMPACT:
        agent_name = "impact_agent"
        stream = stream_impact_agent(messages, project_id, project_context)
        doc_type = DocType.NONE

    else:
        agent_name = "orchestrator"
        doc_type = DocType.NONE
        stream = _stream_general(messages, project_context, data_context, jira_context, project_id)

    async for chunk in stream:
        yield chunk, agent_name, doc_type


async def _stream_general(
    messages: list[dict],
    project_context: str = "",
    data_context: str = "",
    jira_context: str = "",
    project_id: int = 0,
) -> AsyncGenerator[str, None]:
    from tools.knowledge_tools import retrieve_context
    system = GENERAL_SYSTEM
    if project_context:
        system += f"\n\n## Project Context\n{project_context}"
    if data_context:
        system += f"\n\n## Uploaded Data Available\n{data_context}"
    if jira_context:
        system += f"\n\n## JIRA Connected\n{jira_context}"
    # Inject RAG context if available
    if project_id:
        user_query = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_query = m.get("content", "")
                break
        if user_query:
            rag = retrieve_context(project_id, user_query, n_results=3)
            if rag:
                system += f"\n\n{rag}"

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=4096,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
