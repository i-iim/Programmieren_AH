from __future__ import annotations

import re
from pathlib import Path
from uuid import uuid4

from config import ALLOWED_IMAGE_EXTENSIONS, UPLOADS_DIR, ensure_directories


def safe_filename(filename: str) -> str:
    basename = Path(filename).name
    sanitized = re.sub(r"[^A-Za-z0-9._-]+", "_", basename).strip("._")
    return sanitized or "upload"


def save_uploaded_image(uploaded_file, session_id: str) -> dict[str, object]:
    ensure_directories()
    original_filename = uploaded_file.name
    extension = Path(original_filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(f"Unsupported image extension: {extension or '(none)'}")

    session_upload_dir = UPLOADS_DIR / session_id
    session_upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}_{safe_filename(original_filename)}"
    target_path = session_upload_dir / stored_filename
    data = uploaded_file.getvalue()
    target_path.write_bytes(data)

    return {
        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "file_path": str(target_path),
        "mime_type": uploaded_file.type,
        "size_bytes": len(data),
    }
