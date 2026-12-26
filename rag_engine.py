import os
from dotenv import load_dotenv
from google import genai
from ddgs import DDGS
from database import get_connection

load_dotenv()

def get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or "your_" in api_key:
        raise ValueError("Please add your valid GEMINI_API_KEY in the .env file.")
    return genai.Client(api_key=api_key)

def get_local_notes_context(limit_chars=6000) -> str:
    conn = get_connection()
    rows = conn.execute(
        "SELECT filename, subject, extracted_text FROM documents ORDER BY id DESC LIMIT 5"
    ).fetchall()
    conn.close()

    chunks = []
    total = 0
    for row in rows:
        text = (row["extracted_text"] or "").strip()
        if not text:
            continue
        snippet = f"--- File: {row['filename']} ({row['subject']}) ---\n{text[:2000]}"
        chunks.append(snippet)
        total += len(snippet)
        if total >= limit_chars:
            break
    return "\n\n".join(chunks)

def web_cross_check(query: str) -> str:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
        if not results:
            return ""
        return "\n".join(f"- {r.get('title')}: {r.get('body')}" for r in results)
    except Exception:
        return ""

def ask_study_bot(question: str, use_online_check: bool = False) -> str:
    client = get_client()
    notes = get_local_notes_context()
    web_info = web_cross_check(question) if use_online_check else ""

    prompt = f"""You are a helpful, clear AI Study Companion for students and exam aspirants.
Answer the student's question accurately and concisely.

Uploaded Local Notes:
{notes if notes else "No files uploaded yet."}

{"Online Cross-Check Results:\n" + web_info if web_info else ""}

Student Question: {question}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return response.text
def generate_timetable(subject: str, syllabus_text: str, duration: str, hours_per_day: float) -> str:
    client = get_client()
    prompt = f"""You are an expert study planner for students and competitive exam aspirants.
Split the following syllabus into a clear, realistic **{duration}** study timetable.

Subject: {subject}
Available Study Time: {hours_per_day} hours per day

Syllabus:
{syllabus_text}

Instructions:
1. Break the syllabus into logical topics and subtopics.
2. Assign specific Day/Week slots based on {hours_per_day} hours/day.
3. Include short revision and practice slots.
4. Keep the formatting clean, structured, and easy to follow.
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return response.text

def generate_mcqs(subject: str, num_questions: int = 5) -> str:
    client = get_client()
    notes = get_local_notes_context()
    prompt = f"""You are an exam prep tutor. Create {num_questions} clear, practical multiple-choice questions (MCQs) for the subject: **{subject}**.

Use the student's uploaded notes below if relevant; otherwise, create standard exam-level questions on the subject.

Uploaded Notes:
{notes if notes else "No notes uploaded yet."}

Format every question cleanly like this:
Q1. [Question text]
A) [Option A]
B) [Option B]
C) [Option C]
D) [Option D]
Answer: [Correct letter]
Explanation: [1-line explanation]
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return response.text