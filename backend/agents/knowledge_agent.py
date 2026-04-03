"""
Knowledge Agent — RAG over uploaded domain documents.
Retrieves relevant context from ChromaDB, then answers with grounding.
"""

import anthropic
from tools.knowledge_tools import retrieve_context, get_knowledge_stats

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """You are a Domain Knowledge Agent for a Business Analyst AI tool.
You have access to domain-specific documents uploaded by the user (PDFs, DOCX, TXT).
When answering questions, you ground your responses in the provided domain knowledge context.

Guidelines:
- Always reference the source document when citing information from the knowledge base
- If the knowledge base context doesn't contain relevant information, say so clearly
- Combine your BA expertise with the domain knowledge to give actionable answers
- Help users understand domain terminology, processes, and constraints from their documents
- If asked to summarise a document, provide a structured summary with key sections

Format your responses using markdown for clarity."""


def stream_knowledge_agent(
    messages: list[dict],
    project_id: int,
    project_context: str = "",
):
    """Stream knowledge-grounded responses. Yields text chunks."""
    # Extract the latest user query for retrieval
    user_query = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            content = m.get("content", "")
            user_query = content if isinstance(content, str) else str(content)
            break

    # Retrieve relevant context from ChromaDB
    rag_context = retrieve_context(project_id, user_query, n_results=6) if user_query else ""

    # Check knowledge stats for user feedback
    stats = get_knowledge_stats(project_id)
    chunk_count = stats.get("chunks", 0)

    system = SYSTEM_PROMPT
    if project_context:
        system += f"\n\n## Project Context\n{project_context}"

    if rag_context:
        system += f"\n\n{rag_context}"
    elif chunk_count == 0:
        system += (
            "\n\n## Note\nNo domain documents have been uploaded yet for this project. "
            "Upload PDFs, DOCX, or TXT files in the sidebar to ground responses in domain knowledge."
        )
    else:
        system += (
            f"\n\n## Note\nThe knowledge base has {chunk_count} chunks embedded but none matched "
            "the current query closely. Answering from general BA knowledge."
        )

    with client.messages.stream(
        model=MODEL,
        max_tokens=4096,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
