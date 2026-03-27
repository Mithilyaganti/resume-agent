"""Generate tailored resume documents (.docx and PDF)."""
import logging
import subprocess
from pathlib import Path

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

logger = logging.getLogger(__name__)


def generate_resume_docx(
    tailored_text: str,
    job_title: str,
    company: str,
    output_dir: str = "output/resumes",
) -> str:
    """Convert tailored plain text into a formatted .docx file.

    Returns the path to the generated .docx file.
    """
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)

    filename = _safe_filename(job_title, company)
    docx_path = str(path / f"{filename}.docx")

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(4)

    for line in tailored_text.split("\n"):
        line = line.strip()
        if not line:
            continue

        # Detect section headings (lines that look like headings)
        if _is_heading(line):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(_clean_heading(line))
            run.bold = True
            run.font.size = Pt(14)
        # Detect bullet points
        elif line.startswith(("-", "*", "•")):
            doc.add_paragraph(line.lstrip("-*• ").strip(), style="List Bullet")
        else:
            doc.add_paragraph(line)

    doc.save(docx_path)
    logger.info(f"  Generated .docx: {docx_path}")
    return docx_path


def convert_to_pdf(docx_path: str) -> str:
    """Convert a .docx file to PDF using LibreOffice.

    Returns the path to the generated PDF, or the original .docx path
    if conversion fails (graceful fallback).
    """
    pdf_path = docx_path.replace(".docx", ".pdf")
    docx_abs = str(Path(docx_path).resolve())
    output_dir = str(Path(docx_path).parent.resolve())

    try:
        logger.info(f"  Converting to PDF: {docx_path}")
        result = subprocess.run(
            [
                "libreoffice",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", output_dir,
                docx_abs,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode == 0 and Path(pdf_path).exists():
            logger.info(f"  Generated PDF: {pdf_path}")
            return pdf_path
        else:
            logger.warning(f"  PDF conversion failed: {result.stderr[:200]}")
            logger.warning(f"  Falling back to .docx: {docx_path}")
            return docx_path

    except FileNotFoundError:
        logger.warning("  LibreOffice not found, falling back to .docx")
        return docx_path
    except subprocess.TimeoutExpired:
        logger.warning("  PDF conversion timed out, falling back to .docx")
        return docx_path


def generate_resume(
    tailored_text: str,
    job_title: str,
    company: str,
    output_dir: str = "output/resumes",
) -> str:
    """Full pipeline: text → .docx → PDF.

    Returns the path to the final document (PDF preferred, .docx as fallback).
    """
    docx_path = generate_resume_docx(tailored_text, job_title, company, output_dir)
    final_path = convert_to_pdf(docx_path)
    return final_path


def _is_heading(line: str) -> bool:
    """Check if a line looks like a section heading."""
    # Short lines, no ending period, common resume sections
    heading_keywords = [
        "summary", "experience", "education", "skills", "projects",
        "certifications", "awards", "publications", "volunteer",
        "contact", "objective", "profile", "work", "employment",
    ]
    clean = line.lower().strip("#*: ").strip()
    if clean in heading_keywords:
        return True
    # All caps short line
    if line.isupper() and len(line) < 40:
        return True
    # Markdown-style heading
    if line.startswith("#"):
        return True
    return False


def _clean_heading(line: str) -> str:
    """Clean a heading line for display."""
    return line.strip("#*: ").strip()


def _safe_filename(job_title: str, company: str) -> str:
    """Generate a safe filename from job title and company."""
    name = f"resume_{company}_{job_title}".lower()
    name = name.replace("/", "_").replace(" ", "_").replace("-", "_")
    # Remove non-alphanumeric characters
    name = "".join(c for c in name if c.isalnum() or c == "_")
    # Collapse multiple underscores
    while "__" in name:
        name = name.replace("__", "_")
    return name.strip("_")
