"""Load and extract text from .docx resume files."""
import logging
from pathlib import Path

from docx import Document

logger = logging.getLogger(__name__)


def load_resume_text(resume_path: str) -> str:
    """Read a .docx file and return its full text content.

    Preserves paragraph structure with line breaks.
    Raises FileNotFoundError if file doesn't exist.
    """
    path = Path(resume_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {resume_path}")

    doc = Document(str(path))
    paragraphs = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraphs.append(text)

    full_text = "\n".join(paragraphs)
    logger.info(f"Loaded resume: {len(paragraphs)} paragraphs, {len(full_text)} chars from {resume_path}")
    return full_text
