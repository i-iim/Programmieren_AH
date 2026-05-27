from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
GENERATED_DOCS_DIR = DATA_DIR / "generated_docs"
TEMPLATES_DIR = BASE_DIR / "templates"
TEMPLATE_PATH = TEMPLATES_DIR / "template.docx"
DATABASE_PATH = DATA_DIR / "assistant_sessions.sqlite3"

ALLOWED_IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


def ensure_directories() -> None:
    for path in (DATA_DIR, UPLOADS_DIR, GENERATED_DOCS_DIR, TEMPLATES_DIR):
        path.mkdir(parents=True, exist_ok=True)
