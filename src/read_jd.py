"""Read a user-supplied job description from DOCX."""
from docx import Document


def read_jd(docx_path):
    doc = Document(docx_path)
    return "\n".join([p.text for p in doc.paragraphs if p.text.strip()] +
                     [c.text for t in doc.tables for r in t.rows for c in r.cells if c.text.strip()])
