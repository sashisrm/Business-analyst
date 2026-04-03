"""
Knowledge tools — ChromaDB vector store for domain document RAG.
Embeds PDF/DOCX/TXT content into collections per project,
then retrieves relevant chunks for agent context.
"""

import hashlib
import re
from pathlib import Path
from typing import Optional

try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

try:
    from docx import Document as DocxDoc
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

CHROMA_PATH = Path(__file__).parent.parent / "chroma_db"
CHROMA_PATH.mkdir(exist_ok=True)

_client: Optional[object] = None
_ef: Optional[object] = None


def _get_client():
    global _client, _ef
    if not CHROMA_AVAILABLE:
        return None, None
    if _client is None:
        _client = chromadb.PersistentClient(path=str(CHROMA_PATH))
        _ef = embedding_functions.DefaultEmbeddingFunction()
    return _client, _ef


def _collection_name(project_id: int) -> str:
    return f"project_{project_id}_knowledge"


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= chunk_size:
        return [text] if text else []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        # Try to break at sentence boundary
        if end < len(text):
            for sep in (". ", ".\n", "\n\n", "\n", " "):
                idx = text.rfind(sep, start + overlap, end)
                if idx != -1:
                    end = idx + len(sep)
                    break
        chunks.append(text[start:end].strip())
        start = end - overlap
    return [c for c in chunks if c]


def extract_text_from_file(file_path: str) -> str:
    """Extract plain text from PDF, DOCX, or TXT."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        if not PYPDF_AVAILABLE:
            return f"[PDF extraction unavailable — install pypdf]\nFile: {path.name}"
        reader = pypdf.PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if suffix == ".docx":
        if not DOCX_AVAILABLE:
            return f"[DOCX extraction unavailable — install python-docx]\nFile: {path.name}"
        doc = DocxDoc(file_path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")

    return ""


def embed_document(project_id: int, file_path: str, filename: str) -> dict:
    """Chunk and embed a document into the project's ChromaDB collection."""
    client, ef = _get_client()
    if not client:
        return {"status": "skipped", "reason": "chromadb not installed", "chunks": 0}

    text = extract_text_from_file(file_path)
    if not text.strip():
        return {"status": "skipped", "reason": "no text extracted", "chunks": 0}

    chunks = _chunk_text(text)
    if not chunks:
        return {"status": "skipped", "reason": "no chunks produced", "chunks": 0}

    collection = client.get_or_create_collection(
        name=_collection_name(project_id),
        embedding_function=ef,
    )

    ids = [hashlib.md5(f"{filename}_{i}_{c[:30]}".encode()).hexdigest() for i, c in enumerate(chunks)]
    metadatas = [{"filename": filename, "chunk": i, "file_path": file_path} for i in range(len(chunks))]

    collection.upsert(ids=ids, documents=chunks, metadatas=metadatas)
    return {"status": "embedded", "chunks": len(chunks), "filename": filename}


def retrieve_context(project_id: int, query: str, n_results: int = 5) -> str:
    """Retrieve the most relevant chunks for a query. Returns formatted context string."""
    client, ef = _get_client()
    if not client:
        return ""

    try:
        collection = client.get_collection(
            name=_collection_name(project_id),
            embedding_function=ef,
        )
    except Exception:
        return ""

    try:
        results = collection.query(query_texts=[query], n_results=min(n_results, collection.count()))
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        if not docs:
            return ""

        lines = ["## Domain Knowledge Context"]
        seen_files: set[str] = set()
        for doc, meta in zip(docs, metas):
            fname = meta.get("filename", "unknown")
            if fname not in seen_files:
                lines.append(f"\n### From: {fname}")
                seen_files.add(fname)
            lines.append(doc.strip())

        return "\n".join(lines)
    except Exception:
        return ""


def delete_project_knowledge(project_id: int) -> bool:
    """Remove all embeddings for a project."""
    client, _ = _get_client()
    if not client:
        return False
    try:
        client.delete_collection(_collection_name(project_id))
        return True
    except Exception:
        return False


def get_knowledge_stats(project_id: int) -> dict:
    """Return number of chunks embedded for a project."""
    client, ef = _get_client()
    if not client:
        return {"available": False}
    try:
        collection = client.get_collection(
            name=_collection_name(project_id),
            embedding_function=ef,
        )
        return {"available": True, "chunks": collection.count()}
    except Exception:
        return {"available": True, "chunks": 0}
