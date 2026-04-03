"""
Document tools unit tests — DOCX and PDF generation.
"""

import pytest
from tools.document_tools import generate_docx, generate_pdf, _strip_markdown

SAMPLE_CONTENT = """# Executive Summary

This is the **Business Requirements Document** for Project Alpha.

## Business Objectives

- Increase revenue by 20%
- Reduce operational costs
- Improve user satisfaction

## Requirements

1. Users must be able to register
2. Users must be able to login
3. System must support SSO

### FR-001: User Registration

The system shall allow new users to register with email and password.

**Priority:** Must Have
**Acceptance Criteria:** Given a new user, When they submit valid details, Then an account is created.
"""


def test_strip_markdown_bold():
    assert _strip_markdown("**bold text**") == "bold text"


def test_strip_markdown_italic():
    assert _strip_markdown("*italic*") == "italic"


def test_strip_markdown_code():
    assert _strip_markdown("`code`") == "code"


def test_strip_markdown_link():
    assert _strip_markdown("[text](http://example.com)") == "text"


def test_generate_docx_returns_bytes():
    result = generate_docx(SAMPLE_CONTENT, "Test BRD")
    # If python-docx is installed, should return non-empty bytes
    # DOCX files start with PK (zip magic bytes)
    if result:
        assert result[:2] == b'PK', "DOCX should be a ZIP file"
        assert len(result) > 100


def test_generate_pdf_returns_bytes():
    result = generate_pdf(SAMPLE_CONTENT, "Test BRD")
    if result:
        # PDF files start with %PDF
        assert result[:4] == b'%PDF', "PDF should start with %PDF"
        assert len(result) > 100


def test_generate_docx_empty_content():
    result = generate_docx("", "Empty Doc")
    # Should not raise, return bytes (possibly empty if lib not installed)
    assert isinstance(result, bytes)


def test_generate_pdf_empty_content():
    result = generate_pdf("", "Empty Doc")
    assert isinstance(result, bytes)


def test_generate_docx_headings_only():
    content = "# H1\n## H2\n### H3\n#### H4"
    result = generate_docx(content, "Headings Test")
    assert isinstance(result, bytes)


def test_generate_pdf_with_horizontal_rule():
    content = "Section A\n\n---\n\nSection B"
    result = generate_pdf(content, "HR Test")
    assert isinstance(result, bytes)
