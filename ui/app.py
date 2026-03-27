"""Streamlit UI for Resume Agent."""
import json
import tempfile
import os
import sys

import streamlit as st

# Ensure src is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.input.models import JobPosting
from src.browser.screenshot_agent import capture_screenshot
from src.browser.scraper import scrape_job_from_url
from src.resume.loader import load_resume_text
from src.resume.tailor import tailor_resume
from src.resume.generator import generate_resume
from src.delivery.email_sender import send_job_email


st.set_page_config(
    page_title="Resume Agent",
    page_icon="📄",
    layout="centered",
)

st.title("📄 Resume Agent")
st.markdown("AI-powered resume tailoring and job application pipeline")


# --- Session state defaults ---
if "processing" not in st.session_state:
    st.session_state.processing = False
if "results" not in st.session_state:
    st.session_state.results = []


# --- Sidebar: Config ---
with st.sidebar:
    st.header("⚙️ Configuration")
    gemini_key = st.text_input("Gemini API Key", type="password")
    smtp_server = st.text_input("SMTP Server", value="smtp.gmail.com")
    smtp_port = st.number_input("SMTP Port", value=587)
    smtp_user = st.text_input("SMTP Username (email)")
    smtp_pass = st.text_input("SMTP Password / App Password", type="password")
    email_from = st.text_input("From Email", value=smtp_user)
    email_to = st.text_input("To Email")


# --- Main: Input ---
st.header("1. Upload Resume")
resume_file = st.file_uploader("Upload your resume (.docx)", type=["docx"])

st.header("2. Job Input")
input_mode = st.radio("Choose input method", ["Single Job URL", "Excel File"])

jobs: list[JobPosting] = []

if input_mode == "Single Job URL":
    job_url = st.text_input("Job Posting URL", placeholder="https://example.com/jobs/123")
    if job_url:
        jobs = "url"  # marker, actual scraping happens on process
else:
    excel_file = st.file_uploader("Upload job links Excel (.xlsx)", type=["xlsx"])
    json_file = st.file_uploader("Upload job details JSON", type=["json"])

    if excel_file and json_file:
        # Save uploaded files to temp
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as ef:
            ef.write(excel_file.read())
            excel_path = ef.name
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as jf:
            jf.write(json_file.read())
            json_path = jf.name

        from src.input.parser import parse_jobs
        try:
            jobs = parse_jobs(excel_path, json_path)
            st.success(f"Loaded {len(jobs)} jobs from Excel + JSON")
            for j in jobs:
                st.markdown(f"- **{j.title}** @ {j.company}")
        except Exception as e:
            st.error(f"Failed to parse files: {e}")
            jobs = []


# --- Process Button ---
st.header("3. Process & Send")

# Validation
can_process = (
    resume_file is not None
    and jobs
    and gemini_key
    and smtp_user
    and smtp_pass
    and email_to
)

if not can_process:
    st.info("Fill in all fields above to enable processing.")

if st.button("🚀 Process & Send Emails", disabled=not can_process):
    st.session_state.processing = True
    st.session_state.results = []

    # Save resume to temp file
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as rf:
        rf.write(resume_file.read())
        resume_path = rf.name

    # Build job list
    if input_mode == "Single Job URL":
        with st.spinner("Scraping job details from URL..."):
            job = scrape_job_from_url(job_url)
        job_list = [job]
    else:
        job_list = jobs

    total_steps = len(job_list) * 4  # screenshot, tailor, generate, email
    progress = st.progress(0, text="Starting pipeline...")
    status_text = st.empty()
    step = 0

    results = []

    for idx, job in enumerate(job_list):
        job_result = {"job": job, "screenshot": "", "resume": "", "email": False, "errors": []}

        # Step 1: Screenshot
        status_text.text(f"[{idx+1}/{len(job_list)}] 📸 Capturing screenshot for {job.title}...")
        try:
            ss_path = f"output/screenshots/job_{job.id or idx+1}.png"
            os.makedirs(os.path.dirname(ss_path), exist_ok=True)
            ss_result = capture_screenshot(job.url, ss_path)
            if ss_result.success:
                job_result["screenshot"] = ss_result.screenshot_path
            else:
                job_result["errors"].append(f"Screenshot: {ss_result.error}")
        except Exception as e:
            job_result["errors"].append(f"Screenshot: {str(e)[:100]}")
        step += 1
        progress.progress(step / total_steps)

        # Step 2: Tailor resume
        status_text.text(f"[{idx+1}/{len(job_list)}] 🤖 Tailoring resume for {job.title}...")
        try:
            resume_text = load_resume_text(resume_path)
            tailored = tailor_resume(resume_text, job, gemini_key)
        except Exception as e:
            job_result["errors"].append(f"Tailor: {str(e)[:100]}")
            tailored = ""
        step += 1
        progress.progress(step / total_steps)

        # Step 3: Generate PDF
        status_text.text(f"[{idx+1}/{len(job_list)}] 📄 Generating PDF for {job.title}...")
        if tailored:
            try:
                pdf_path = generate_resume(tailored, job.title, job.company)
                job_result["resume"] = pdf_path
            except Exception as e:
                job_result["errors"].append(f"Generate: {str(e)[:100]}")
        step += 1
        progress.progress(step / total_steps)

        # Step 4: Send email
        status_text.text(f"[{idx+1}/{len(job_list)}] 📧 Sending email for {job.title}...")
        if job_result["resume"]:
            try:
                sent = send_job_email(
                    job=job,
                    resume_path=job_result["resume"],
                    screenshot_path=job_result["screenshot"],
                    smtp_server=smtp_server,
                    smtp_port=int(smtp_port),
                    smtp_username=smtp_user,
                    smtp_password=smtp_pass,
                    email_from=email_from or smtp_user,
                    email_to=email_to,
                )
                job_result["email"] = sent
                if not sent:
                    job_result["errors"].append("Email: delivery failed")
            except Exception as e:
                job_result["errors"].append(f"Email: {str(e)[:100]}")
        step += 1
        progress.progress(step / total_steps)

        results.append(job_result)

    progress.progress(1.0, text="Complete!")
    status_text.text("✅ Pipeline finished!")
    st.session_state.processing = False
    st.session_state.results = results


# --- Results ---
if st.session_state.results:
    st.header("📊 Results")
    for r in st.session_state.results:
        job = r["job"]
        core_ok = r["resume"] and r["email"]
        icon = "✅" if core_ok else "❌"

        with st.expander(f"{icon} {job.title} @ {job.company}", expanded=not core_ok):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Screenshot:** {'✅' if r['screenshot'] else '⚠️ Failed'}")
                st.markdown(f"**Resume PDF:** {'✅' if r['resume'] else '❌ Failed'}")
            with col2:
                st.markdown(f"**Email:** {'✅ Sent' if r['email'] else '❌ Failed'}")
                st.markdown(f"**URL:** {job.url}")

            if r["errors"]:
                st.markdown("**Errors:**")
                for err in r["errors"]:
                    st.warning(err)

            if r["resume"] and os.path.exists(r["resume"]):
                with open(r["resume"], "rb") as f:
                    st.download_button(
                        f"📥 Download {os.path.basename(r['resume'])}",
                        f.read(),
                        file_name=os.path.basename(r["resume"]),
                        mime="application/pdf",
                        key=f"dl_{job.id}",
                    )
