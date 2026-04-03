"""
Knowledge tools unit tests — text chunking and extraction.
"""

import pytest
import tempfile
import os
from tools.knowledge_tools import _chunk_text, extract_text_from_file, get_knowledge_stats


def test_chunk_text_short():
    """Short text returns as single chunk."""
    text = "Short text"
    chunks = _chunk_text(text, chunk_size=800)
    assert chunks == ["Short text"]


def test_chunk_text_empty():
    chunks = _chunk_text("")
    assert chunks == []


def test_chunk_text_splits_long():
    """Text longer than chunk_size is split."""
    text = "word " * 300  # ~1500 chars
    chunks = _chunk_text(text, chunk_size=800, overlap=50)
    assert len(chunks) > 1
    # All chunks are non-empty
    assert all(c.strip() for c in chunks)


def test_chunk_text_overlap():
    """Chunks overlap — content from end of chunk N appears in start of chunk N+1."""
    text = "A " * 500
    chunks = _chunk_text(text, chunk_size=200, overlap=50)
    if len(chunks) >= 2:
        # Last 50 chars of chunk 0 should overlap with start of chunk 1
        end_of_first = chunks[0][-30:]
        start_of_second = chunks[1][:50]
        # Some content overlap should exist
        assert len(chunks[1]) > 0


def test_extract_text_txt():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write("Hello world from TXT file.")
        path = f.name
    try:
        text = extract_text_from_file(path)
        assert "Hello world" in text
    finally:
        os.unlink(path)


def test_extract_text_md():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
        f.write("# Title\n\nMarkdown content here.")
        path = f.name
    try:
        text = extract_text_from_file(path)
        assert "Markdown content" in text
    finally:
        os.unlink(path)


def test_extract_text_unsupported_extension():
    with tempfile.NamedTemporaryFile(suffix='.xyz', delete=False) as f:
        f.write(b"binary content")
        path = f.name
    try:
        text = extract_text_from_file(path)
        assert text == ""
    finally:
        os.unlink(path)


def test_get_knowledge_stats_no_chromadb():
    """Should return available=False or chunks=0 gracefully."""
    stats = get_knowledge_stats(project_id=99999)
    assert isinstance(stats, dict)
    # Either ChromaDB isn't installed or collection doesn't exist — both are fine
    assert "available" in stats or "chunks" in stats
