import re
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile
from fastapi import HTTPException
from docx import Document
from pypdf import PdfReader
from .config import MAX_UPLOAD
from .engine import extract_skills


def parse_resume(filename, data):
    filename = PurePosixPath((filename or "").replace("\\", "/")).name
    if not filename or len(filename) > 200 or len(data) > MAX_UPLOAD or not data:
        raise HTTPException(400, "File must be nonempty and at most 5 MB")
    ext = filename.rsplit(".", 1)[-1].lower()
    try:
        if ext == "pdf" and data.startswith(b"%PDF-"):
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted or len(reader.pages) > 100:
                raise ValueError("Encrypted or oversized PDF")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif ext == "docx" and data.startswith(b"PK"):
            with ZipFile(BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(e.file_size for e in entries) > 20 * 1024 * 1024:
                    raise ValueError("Oversized document")
                if any(e.flag_bits & 1 for e in entries):
                    raise ValueError("Encrypted document")
            doc = Document(BytesIO(data))
            text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
        elif ext == "txt":
            text = data.decode("utf-8-sig")
            if any(ord(c) < 32 and c not in "\n\r\t" for c in text) or text.startswith(("%PDF", "PK")):
                raise ValueError("Not a plain text document")
        else:
            raise ValueError("Unsupported file type")
        text = text.strip()[:100000]
        if not text:
            raise ValueError("No text found; scanned PDFs require OCR before upload")
    except Exception as exc:
        raise HTTPException(422, "Could not parse this PDF, DOCX or UTF-8 TXT. Scanned PDFs require OCR.") from exc
    email = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    years = re.search(r"(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?(?:professional\s+)?experience", text, re.I)
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    name = first_line[:160] if len(first_line) < 80 and "@" not in first_line else "Review candidate name"
    skills = extract_skills(text)
    experience = float(years[1]) if years and float(years[1]) <= 80 else None
    confidence = round((int(name != "Review candidate name") + int(bool(email)) + int(bool(skills)) + int(experience is not None)) / 4, 2)
    details = extract_sections(text)
    return filename, text, confidence, {"name": name, "email": email[0] if email else "", "skills": skills,
                                       "experience": experience, "summary": text[:6000], "headline": "", "location": "",
                                       "details": details}


def extract_sections(text):
    """Extract explicitly labeled sections; unrecognized content stays in source text."""
    headings = {"education": "education", "certifications": "qualifications", "qualifications": "qualifications",
                "projects": "projects", "selected projects": "projects", "work experience": "work",
                "employment history": "work", "experience": "work"}
    result = {"education": [], "qualifications": [], "projects": [], "work": []}
    section = None
    for line in text.splitlines():
        line = line.strip().lstrip("•- ").strip()
        if not line:
            continue
        key = line.rstrip(":").casefold()
        if key in headings:
            section = headings[key]
        elif key in ("skills", "summary", "professional summary", "contact"):
            section = None
        elif section and section != "work" and len(result[section]) < 50:
            result[section].append(line[:3000])
        elif section == "work" and len(result["work"]) < 50:
            # Populate fields only when explicitly labeled in the source.
            labeled = re.match(r"^(title|job title|company|employer|dates|responsibilities)\s*:\s*(.+)$", line, re.I)
            if labeled:
                key = {"job title": "title", "employer": "company"}.get(labeled[1].lower(), labeled[1].lower())
                if not result["work"] or (key == "title" and result["work"][-1].get("title")):
                    result["work"].append({})
                result["work"][-1][key] = labeled[2][:(3000 if key == "responsibilities" else 160)]
            else:
                result["work"].append({"responsibilities": line[:3000]})
    return result
