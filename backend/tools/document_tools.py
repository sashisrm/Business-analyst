"""
Document export tools — generate DOCX and PDF from markdown content.
Uses python-docx for DOCX and fpdf2 for PDF.
"""

import re
import io
from pathlib import Path

try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False

DOCS_DIR = Path(__file__).parent.parent / "generated_docs"
DOCS_DIR.mkdir(exist_ok=True)


def _strip_markdown(text: str) -> str:
    """Remove markdown syntax for plain-text rendering."""
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'`(.*?)`', r'\1', text)
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    return text


def generate_docx(content: str, title: str = "Document") -> bytes:
    """Convert markdown content to a formatted DOCX file. Returns bytes."""
    if not DOCX_AVAILABLE:
        return b""

    doc = Document()

    # Title
    title_para = doc.add_heading(title, level=0)
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()

    lines = content.split('\n')
    for line in lines:
        stripped = line.rstrip()

        if stripped.startswith('#### '):
            doc.add_heading(_strip_markdown(stripped[5:]), level=4)
        elif stripped.startswith('### '):
            doc.add_heading(_strip_markdown(stripped[4:]), level=3)
        elif stripped.startswith('## '):
            doc.add_heading(_strip_markdown(stripped[3:]), level=2)
        elif stripped.startswith('# '):
            doc.add_heading(_strip_markdown(stripped[2:]), level=1)
        elif stripped.startswith('- ') or stripped.startswith('* '):
            p = doc.add_paragraph(style='List Bullet')
            p.text = _strip_markdown(stripped[2:])
        elif re.match(r'^\d+\. ', stripped):
            p = doc.add_paragraph(style='List Number')
            p.text = _strip_markdown(re.sub(r'^\d+\. ', '', stripped))
        elif stripped == '' or stripped == '---':
            doc.add_paragraph()
        else:
            para = doc.add_paragraph()
            parts = re.split(r'(\*\*.*?\*\*)', stripped)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = para.add_run(part[2:-2])
                    run.bold = True
                else:
                    para.add_run(_strip_markdown(part))

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def generate_pdf(content: str, title: str = "Document") -> bytes:
    """Convert markdown content to a PDF file. Returns bytes."""
    if not FPDF_AVAILABLE:
        return b""

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(20, 20, 20)

    # Title
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(0, 10, title, align="C")
    pdf.ln(6)

    lines = content.split('\n')
    for line in lines:
        stripped = line.rstrip()
        clean = _strip_markdown(stripped)

        if not clean:
            pdf.ln(3)
            continue

        if stripped.startswith('#### '):
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(60, 60, 60)
            text = clean.lstrip('#').strip()
            pdf.multi_cell(0, 7, text)
            pdf.ln(1)
        elif stripped.startswith('### '):
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(40, 40, 40)
            text = clean.lstrip('#').strip()
            pdf.multi_cell(0, 8, text)
            pdf.ln(2)
        elif stripped.startswith('## '):
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_text_color(20, 80, 180)
            text = clean.lstrip('#').strip()
            pdf.multi_cell(0, 9, text)
            pdf.ln(2)
        elif stripped.startswith('# '):
            pdf.ln(4)
            pdf.set_font("Helvetica", "B", 16)
            pdf.set_text_color(20, 60, 160)
            text = clean.lstrip('#').strip()
            pdf.multi_cell(0, 10, text)
            pdf.ln(3)
        elif stripped.startswith('- ') or stripped.startswith('* '):
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(50, 50, 50)
            pdf.set_x(25)
            pdf.multi_cell(0, 6, f"\u2022 {clean[2:]}")
        elif stripped == '---':
            pdf.ln(2)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(20, pdf.get_y(), 190, pdf.get_y())
            pdf.ln(2)
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(50, 50, 50)
            pdf.set_x(20)
            pdf.multi_cell(0, 6, clean)

    return bytes(pdf.output())


def save_document_files(content: str, title: str, project_id: int, doc_id: int) -> dict[str, str]:
    """Save DOCX and PDF to disk. Returns dict with file paths."""
    safe_title = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')[:50]
    base = DOCS_DIR / f"p{project_id}_d{doc_id}_{safe_title}"

    paths = {}
    docx_bytes = generate_docx(content, title)
    if docx_bytes:
        path = str(base) + ".docx"
        with open(path, "wb") as f:
            f.write(docx_bytes)
        paths["docx"] = path

    pdf_bytes = generate_pdf(content, title)
    if pdf_bytes:
        path = str(base) + ".pdf"
        with open(path, "wb") as f:
            f.write(pdf_bytes)
        paths["pdf"] = path

    return paths
