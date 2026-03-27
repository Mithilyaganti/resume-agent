"""Generate a sample candidate resume (Alex Morgan) as .docx."""
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def create_sample_resume(output_path: str = "resume/candidate_resume.docx") -> str:
    """Create a realistic SWE resume covering all 5 Nexus Systems roles."""
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(4)

    # --- Header ---
    name = doc.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name.add_run("Alex Morgan")
    run.bold = True
    run.font.size = Pt(22)

    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.add_run("alex.morgan@email.com | (555) 123-4567 | San Francisco, CA | github.com/alexmorgan")

    # --- Summary ---
    _add_heading(doc, "Summary")
    doc.add_paragraph(
        "Versatile full-stack software engineer with 4 years of experience building "
        "production systems across backend services, frontend applications, ML pipelines, "
        "and cloud infrastructure. Passionate about writing clean, maintainable code and "
        "delivering features end to end."
    )

    # --- Experience ---
    _add_heading(doc, "Experience")

    _add_job(
        doc,
        "Software Engineer",
        "TechFlow Inc.",
        "Jan 2023 – Present",
        [
            "Designed and built RESTful APIs using Python (FastAPI) serving 50k+ daily requests",
            "Led migration of legacy PostgreSQL schemas to a microservices architecture, reducing query latency by 40%",
            "Built React + TypeScript dashboard with Redux state management, achieving WCAG 2.1 AA compliance",
            "Implemented CI/CD pipelines with GitHub Actions, automating Docker-based deployments to AWS ECS",
            "Trained and deployed a recommendation model using PyTorch, improving user engagement by 15%",
        ],
    )

    _add_job(
        doc,
        "Junior Software Engineer",
        "DataStream Analytics",
        "Jun 2021 – Dec 2022",
        [
            "Developed data ingestion pipelines processing 10M+ records daily using Python and Apache Spark",
            "Built monitoring dashboards with Prometheus and Grafana for Kubernetes cluster observability",
            "Maintained Terraform modules for multi-environment AWS infrastructure (VPC, ECS, RDS, S3)",
            "Created React component library with Storybook, used across 3 product teams",
            "Implemented ML model serving with MLflow experiment tracking for A/B testing",
        ],
    )

    # --- Projects ---
    _add_heading(doc, "Projects")

    _add_project(
        doc,
        "Full-Stack Task Management App",
        "Django REST Framework backend with PostgreSQL, React frontend with Zustand state management, "
        "deployed on AWS Lambda with serverless architecture.",
    )

    _add_project(
        doc,
        "NLP Sentiment Analysis Pipeline",
        "Built an end-to-end NLP pipeline using PyTorch and Hugging Face transformers, "
        "with feature engineering on large-scale text data and MLflow experiment tracking.",
    )

    _add_project(
        doc,
        "GitOps Deployment Platform",
        "Designed ArgoCD-based GitOps workflow for Kubernetes deployments, "
        "with Helm charts and multi-cloud support across AWS and GCP.",
    )

    # --- Skills ---
    _add_heading(doc, "Skills")

    skills = {
        "Backend": "Python, Go, FastAPI, Django, Node.js, REST APIs, GraphQL",
        "Frontend": "React, TypeScript, JavaScript (ES6+), HTML, CSS, Redux, Zustand",
        "Databases": "PostgreSQL, MySQL, Redis, MongoDB, SQLAlchemy, Prisma",
        "ML / Data": "PyTorch, TensorFlow, scikit-learn, Pandas, Spark, MLflow, NLP",
        "DevOps": "Docker, Kubernetes, Helm, Terraform, AWS, GCP, GitHub Actions, ArgoCD",
        "Monitoring": "Prometheus, Grafana, Datadog, CloudWatch",
        "Practices": "CI/CD, TDD, Agile, Code Review, System Design",
    }

    for category, items in skills.items():
        p = doc.add_paragraph()
        run = p.add_run(f"{category}: ")
        run.bold = True
        p.add_run(items)

    # --- Education ---
    _add_heading(doc, "Education")
    p = doc.add_paragraph()
    run = p.add_run("B.S. Computer Science")
    run.bold = True
    p.add_run(" — University of California, Berkeley (2021)")

    # Save
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output))
    print(f"Sample resume created: {output}")
    return str(output)


def _add_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(14)


def _add_job(doc: Document, title: str, company: str, dates: str, bullets: list[str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    run = p.add_run(f"{title} — {company}")
    run.bold = True
    p.add_run(f"  |  {dates}")

    for bullet in bullets:
        doc.add_paragraph(bullet, style="List Bullet")


def _add_project(doc: Document, name: str, description: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(f"{name}: ")
    run.bold = True
    p.add_run(description)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "resume/candidate_resume.docx"
    create_sample_resume(path)
