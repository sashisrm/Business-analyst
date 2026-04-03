"""
Document Agent — Claude Sonnet 4.6.
Generates BRD, FRD, PRD, User Stories, and User Guides from conversation context.
"""

import anthropic
from agents.intent_classifier import DocType

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"


def get_doc_label(doc_type: DocType) -> str:
    return {
        DocType.BRD: "Business Requirements Document",
        DocType.FRD: "Functional Requirements Document",
        DocType.PRD: "Product Requirements Document",
        DocType.USER_STORY: "User Stories",
        DocType.USER_GUIDE: "User Guide",
        DocType.NONE: "Document",
    }.get(doc_type, "Document")


_DOC_INSTRUCTIONS: dict[DocType, str] = {
    DocType.BRD: """Generate a complete Business Requirements Document (BRD) with the following sections:
1. Executive Summary
2. Business Objectives & Success Metrics
3. Stakeholders
4. Current State / As-Is Analysis
5. Proposed Solution / To-Be State
6. Business Requirements (numbered, MoSCoW prioritised)
7. Assumptions & Constraints
8. Out of Scope
9. Risks & Mitigation
10. Approval Sign-off""",

    DocType.FRD: """Generate a complete Functional Requirements Document (FRD) with:
1. Introduction & Purpose
2. System Overview
3. User Roles & Permissions
4. Functional Requirements (numbered FR-001, FR-002...)
   - Each requirement: Description, Priority, Acceptance Criteria
5. Data Requirements & Data Dictionary
6. Integration Requirements
7. Error Handling & Edge Cases
8. Non-Functional Requirements
9. Appendix: Use Case Diagrams (described in text)""",

    DocType.PRD: """Generate a complete Product Requirements Document (PRD) with:
1. Product Vision & Problem Statement
2. Target Users & Personas
3. Goals & Non-Goals
4. User Stories (high-level)
5. Feature Requirements (prioritised with user value)
6. UX / Design Principles
7. Technical Constraints
8. Success Metrics & KPIs
9. Release Milestones
10. Open Questions""",

    DocType.USER_STORY: """Generate a comprehensive set of User Stories in the format:
**As a [role], I want [goal] so that [benefit]**

For each story include:
- Acceptance Criteria (Gherkin Given/When/Then format)
- Story Points estimate (1, 2, 3, 5, 8, 13)
- Priority (Must Have / Should Have / Could Have)
- Dependencies

Group stories by Epic. Include at least 3–5 stories per major feature.""",

    DocType.USER_GUIDE: """Generate a complete User Guide with:
1. Introduction & Purpose
2. Getting Started (setup, login, navigation overview)
3. Feature Walkthroughs (step-by-step with numbered instructions)
4. Screenshots/Diagrams placeholders ([SCREENSHOT: description])
5. Tips & Best Practices
6. Troubleshooting (common issues + solutions)
7. FAQ
8. Glossary
9. Support & Contact""",
}

_BASE_SYSTEM = """You are an expert Business Analyst and technical writer.
Generate professional, complete, production-ready documents based on the conversation context.
Use markdown formatting with proper headings, tables, and lists.
Be thorough and specific — avoid placeholder text like "add details here".
Base the document on requirements and context discussed in the conversation."""


async def stream_document_agent(
    messages: list[dict],
    doc_type: DocType,
    project_context: str = "",
):
    instructions = _DOC_INSTRUCTIONS.get(doc_type, "Generate a professional requirements document.")
    system = f"{_BASE_SYSTEM}\n\n## Document Type\n{get_doc_label(doc_type)}\n\n## Instructions\n{instructions}"
    if project_context:
        system += f"\n\n## Project Context\n{project_context}"

    with client.messages.stream(
        model=MODEL,
        max_tokens=8096,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
