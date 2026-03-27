"""Tests for the input parser module."""
import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook
from src.input.parser import parse_jobs, _parse_excel, _parse_json
from src.input.models import JobPosting, PipelineResult


def _create_test_excel(path: str) -> None:
    """Create a test Excel file matching option2_job_links.xlsx format."""
    wb = Workbook()
    ws = wb.active
    ws.append(["#", "Job Title", "Company", "URL", "Resume Path"])
    ws.append([1, "Backend Engineer", "TestCo", "https://test.co/1", "./resume/test.docx"])
    ws.append([2, "Frontend Engineer", "TestCo", "https://test.co/2", "./resume/test.docx"])
    wb.save(path)


def _create_test_json(path: str) -> None:
    """Create a test JSON file matching option2_jobs.json format."""
    data = {
        "jobs": [
            {
                "id": 1,
                "title": "Backend Engineer",
                "company": "TestCo",
                "url": "https://test.co/1",
                "description": "Build APIs",
                "requirements": ["Python", "REST"],
                "nice_to_have": ["Kubernetes"],
            },
            {
                "id": 2,
                "title": "Frontend Engineer",
                "company": "TestCo",
                "url": "https://test.co/2",
                "description": "Build UIs",
                "requirements": ["React", "TypeScript"],
                "nice_to_have": [],
            },
        ]
    }
    with open(path, "w") as f:
        json.dump(data, f)


# --- Tests ---

def test_parse_excel():
    """Test Excel parsing returns correct number of rows."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        _create_test_excel(f.name)
        jobs = _parse_excel(f.name)
        os.unlink(f.name)

    assert len(jobs) == 2
    assert jobs[0]["id"] == 1
    assert jobs[0]["title"] == "Backend Engineer"
    assert jobs[1]["url"] == "https://test.co/2"


def test_parse_json():
    """Test JSON parsing returns job list."""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        _create_test_json(f.name)
        jobs = _parse_json(f.name)
        os.unlink(f.name)

    assert len(jobs) == 2
    assert jobs[0]["description"] == "Build APIs"
    assert jobs[1]["requirements"] == ["React", "TypeScript"]


def test_parse_jobs_join():
    """Test Excel + JSON are joined correctly on id."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as ef:
        _create_test_excel(ef.name)
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as jf:
            _create_test_json(jf.name)
            jobs = parse_jobs(ef.name, jf.name)
            os.unlink(jf.name)
        os.unlink(ef.name)

    assert len(jobs) == 2
    assert isinstance(jobs[0], JobPosting)
    assert jobs[0].title == "Backend Engineer"
    assert jobs[0].description == "Build APIs"
    assert jobs[0].requirements == ["Python", "REST"]
    assert jobs[0].resume_path == "./resume/test.docx"


def test_parse_jobs_missing_json_id():
    """Test that Excel rows without matching JSON id are skipped."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as ef:
        wb = Workbook()
        ws = wb.active
        ws.append(["#", "Job Title", "Company", "URL", "Resume Path"])
        ws.append([1, "Backend", "TestCo", "https://test.co/1", "./r.docx"])
        ws.append([99, "Missing", "TestCo", "https://test.co/99", "./r.docx"])
        wb.save(ef.name)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as jf:
            _create_test_json(jf.name)
            jobs = parse_jobs(ef.name, jf.name)
            os.unlink(jf.name)
        os.unlink(ef.name)

    assert len(jobs) == 1
    assert jobs[0].id == 1


def test_parse_empty_excel():
    """Test empty Excel raises ValueError."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        wb = Workbook()
        ws = wb.active
        ws.append(["#", "Job Title"])
        wb.save(f.name)
        try:
            _parse_excel(f.name)
            assert False, "Should have raised ValueError"
        except ValueError:
            pass
        finally:
            os.unlink(f.name)


def test_parse_missing_file():
    """Test missing file raises FileNotFoundError."""
    try:
        _parse_excel("/nonexistent/file.xlsx")
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        pass


def test_job_posting_model():
    """Test JobPosting dataclass."""
    job = JobPosting(
        id=1,
        title="Engineer",
        company="TestCo",
        url="https://test.co",
        description="Do stuff",
        requirements=["Python"],
        nice_to_have=["Go"],
    )
    assert job.id == 1
    assert job.title == "Engineer"
    assert job.requirements == ["Python"]
    assert job.nice_to_have == ["Go"]
    assert job.resume_path == ""


def test_pipeline_result_model():
    """Test PipelineResult dataclass."""
    job = JobPosting(
        id=1, title="Test", company="Test", url="https://test",
        description="Test", requirements=[],
    )
    result = PipelineResult(job=job)
    assert result.success is True
    assert result.screenshot_path == ""
    assert result.resume_path == ""
    assert result.email_sent is False
    assert result.errors == []

    result.add_error("Something failed")
    assert result.success is False
    assert result.errors == ["Something failed"]


def test_pipeline_result_success():
    """Test PipelineResult.success property."""
    job = JobPosting(
        id=1, title="Test", company="Test", url="https://test",
        description="Test", requirements=[],
    )
    result = PipelineResult(
        job=job,
        screenshot_path="/path/to/ss.png",
        resume_path="/path/to/resume.pdf",
        email_sent=True,
    )
    assert result.success is True

    result.add_error("Minor issue")
    assert result.success is False


if __name__ == "__main__":
    tests = [
        test_parse_excel,
        test_parse_json,
        test_parse_jobs_join,
        test_parse_jobs_missing_json_id,
        test_parse_empty_excel,
        test_parse_missing_file,
        test_job_posting_model,
        test_pipeline_result_model,
        test_pipeline_result_success,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            print(f"  PASS: {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL: {test.__name__} — {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed, {passed + failed} total")
