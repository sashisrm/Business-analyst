"""
Intent classifier unit tests — pure logic, no I/O.
"""

import pytest
from agents.intent_classifier import classify_intent, Intent, DocType


@pytest.mark.parametrize("message,expected_intent,expected_doc", [
    # Document generation
    ("Generate a BRD for this project", Intent.DOCUMENT, DocType.BRD),
    ("Create an FRD for the payment module", Intent.DOCUMENT, DocType.FRD),
    ("Write a PRD for the mobile app", Intent.DOCUMENT, DocType.PRD),
    ("Create user stories for login", Intent.DOCUMENT, DocType.USER_STORY),
    ("Write a user guide for the admin dashboard", Intent.DOCUMENT, DocType.USER_GUIDE),

    # Requirements
    ("Elicit requirements for a patient booking system", Intent.REQUIREMENTS, DocType.NONE),
    ("Gather requirements from stakeholders", Intent.REQUIREMENTS, DocType.NONE),

    # Epic/Story
    ("Decompose the auth feature into epics and stories", Intent.EPIC_STORY, DocType.NONE),
    ("Break down the reporting module with story points", Intent.EPIC_STORY, DocType.NONE),

    # Process mapping
    ("Map the customer onboarding workflow", Intent.PROCESS_MAP, DocType.NONE),
    ("Draw a swimlane diagram for order fulfilment", Intent.PROCESS_MAP, DocType.NONE),
    ("Create a flowchart for the checkout process", Intent.PROCESS_MAP, DocType.NONE),

    # Data analysis
    ("Analyze the uploaded CSV data", Intent.DATA_ANALYSIS, DocType.NONE),
    ("Show me revenue trends as a chart", Intent.DATA_ANALYSIS, DocType.NONE),
    ("What KPIs should I track from this dataset?", Intent.DATA_ANALYSIS, DocType.NONE),

    # JIRA
    ("Push the epics and stories to JIRA", Intent.JIRA, DocType.NONE),
    ("Show me the current sprint", Intent.JIRA, DocType.NONE),
    ("What's in the JIRA backlog?", Intent.JIRA, DocType.NONE),
    ("Create a ticket for the login bug", Intent.JIRA, DocType.NONE),

    # Knowledge RAG
    ("What does the uploaded document say about data retention?", Intent.KNOWLEDGE, DocType.NONE),
    ("Find any mention of SLA in the knowledge base", Intent.KNOWLEDGE, DocType.NONE),

    # Code impact
    ("What code files are impacted if we add MFA?", Intent.CODE_IMPACT, DocType.NONE),
    ("Analyse code impact of the new payment gateway requirement", Intent.CODE_IMPACT, DocType.NONE),

    # General fallback
    ("Hello, how are you?", Intent.GENERAL, DocType.NONE),
    ("What can you help me with?", Intent.GENERAL, DocType.NONE),
])
def test_classify_intent(message: str, expected_intent: Intent, expected_doc: DocType):
    intent, doc_type = classify_intent(message)
    assert intent == expected_intent, f"Expected {expected_intent}, got {intent} for: '{message}'"
    assert doc_type == expected_doc, f"Expected doc_type {expected_doc}, got {doc_type} for: '{message}'"


def test_brd_keyword_case_insensitive():
    intent, doc_type = classify_intent("generate a BRD")
    assert intent == Intent.DOCUMENT
    assert doc_type == DocType.BRD


def test_jira_takes_priority_over_process():
    # "push to jira" should be JIRA not process
    intent, _ = classify_intent("push the backlog to jira")
    assert intent == Intent.JIRA
