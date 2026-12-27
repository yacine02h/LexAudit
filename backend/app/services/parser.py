import io
import re
from typing import List
from pypdf import PdfReader
from docx import Document


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Extract plain text from PDF, DOCX, or plain text bytes."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(p.strip() for p in pages if p.strip())

    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)

    # Fallback for .txt / .md / pasted text
    return content.decode("utf-8", errors="replace").strip()


_CLAUSE_HEADING_RE = re.compile(
    r"^(?:"
    r"(?:Article|Section|Clause|ARTICLE|SECTION|CLAUSE)\s+\d+[\.\:\-]?"
    r"|\d+(?:\.\d+)*[\.\)]\s+"
    r"|(?:المادة|البند|الفصل)\s+\d+[\.\:\-]?"
    r")",
    re.MULTILINE,
)


def split_into_clauses(text: str) -> List[dict]:
    """Split contract text into structured clauses with id, title, and text."""
    cleaned = re.sub(r"\r\n?", "\n", text).strip()
    if not cleaned:
        return []

    matches = list(_CLAUSE_HEADING_RE.finditer(cleaned))
    clauses: List[dict] = []

    if len(matches) >= 2:
        # Include any preamble before the first heading if substantial
        if matches[0].start() > 40:
            preamble = cleaned[: matches[0].start()].strip()
            if preamble:
                clauses.append(
                    {
                        "id": "clause-0",
                        "title": "Preamble & Parties",
                        "text": preamble,
                    }
                )

        for idx, match in enumerate(matches):
            start = match.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
            block = cleaned[start:end].strip()
            if not block:
                continue
            lines = block.split("\n", 1)
            title = lines[0].strip()[:120]
            clauses.append(
                {
                    "id": f"clause-{len(clauses) + 1}",
                    "title": title,
                    "text": block,
                }
            )
    else:
        # Fallback: split by double newlines
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", cleaned) if p.strip()]
        for idx, para in enumerate(paragraphs):
            first_line = para.split("\n", 1)[0].strip()[:80]
            clauses.append(
                {
                    "id": f"clause-{idx + 1}",
                    "title": first_line if len(first_line) < 80 else f"Clause {idx + 1}",
                    "text": para,
                }
            )

    return clauses
