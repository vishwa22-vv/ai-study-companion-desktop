# AI Study Companion Desktop

A local-first Python desktop study assistant built for students and exam aspirants. It organizes local study materials (PDF, DOC/DOCX, and images), answers doubts with optional web verification, splits syllabi into structured timetables, generates daily MCQs, and tracks study hours—all stored locally in SQLite.

## Features
- **Study Chat:** Upload PDF, DOC/DOCX, or image notes and ask questions or request summaries powered by the Gemini API, with optional `ddgs` online cross-checking.
- **Syllabus & Timetable Generator:** Paste a syllabus or topic list and generate a realistic 1-Day, 3-Day, 1-Week, or 1-Month study timetable saved locally.
- **Daily MCQs:** Generate practice multiple-choice questions (3, 5, or 10) with answers and 1-line explanations based on your uploaded notes.
- **Study Timer & Productivity Reports:** Built-in session timer with Start, Pause, Reset, and Save Session controls, plus **Today**, **Last 7 Days**, and **Last 30 Days** breakdowns by subject.

## Tech Stack
- **UI:** Python, CustomTkinter
- **Database:** SQLite (`study_companion.db`)
- **AI Engine:** Google Gemini API (`gemini-3.5-flash-lite`)
- **Web Verification:** `ddgs` (DuckDuckGo Search)
- **File Parsing:** PyMuPDF (`pymupdf`), `python-docx`, image text extraction

## Project Structure
```text
ai-study-companion-desktop/
├── app.py              # Main CustomTkinter desktop UI (4 tabs)
├── rag_engine.py       # Gemini API calls, RAG context & ddgs web check
├── database.py         # SQLite schema & connection management
├── file_manager.py     # Local file storage & text extraction
├── requirements.txt    # Python dependencies
├── .env                # Local API key (excluded from Git)
├── .gitignore          # Protects .env, DB, and uploads/
└── README.md