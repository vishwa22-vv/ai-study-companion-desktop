import shutil
from pathlib import Path
import pymupdf  # PyMuPDF
from docx import Document
from PIL import Image
import pytesseract

BASE_DIR = Path(__file__).parent
UPLOADS_DIR = BASE_DIR / "uploads"

def ensure_folders():
    for sub in ["pdfs", "docs", "images"]:
        (UPLOADS_DIR / sub).mkdir(parents=True, exist_ok=True)

def save_and_extract(source_path: str, subject: str = "General"):
    ensure_folders()
    src = Path(source_path)
    ext = src.suffix.lower()

    if ext == ".pdf":
        target_dir = UPLOADS_DIR / "pdfs"
        file_type = "pdf"
    elif ext in [".docx", ".doc"]:
        target_dir = UPLOADS_DIR / "docs"
        file_type = "doc"
    elif ext in [".png", ".jpg", ".jpeg", ".webp"]:
        target_dir = UPLOADS_DIR / "images"
        file_type = "image"
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    dest = target_dir / src.name
    shutil.copy2(src, dest)

    text = extract_text(dest, file_type)
    return {
        "subject": subject,
        "filename": src.name,
        "file_type": file_type,
        "file_path": str(dest),
        "extracted_text": text
    }

def extract_text(file_path: Path, file_type: str) -> str:
    try:
        if file_type == "pdf":
            doc = pymupdf.open(file_path)
            return "\n".join(page.get_text() for page in doc).strip()
        elif file_type == "doc":
            doc = Document(str(file_path))
            return "\n".join(p.text for p in doc.paragraphs).strip()
        elif file_type == "image":
            img = Image.open(file_path)
            return pytesseract.image_to_string(img).strip()
    except Exception as e:
        return f"[Text extraction note: {e}]"
    return ""