"""Secure image upload helpers: content sniffing, random filenames, safe deletion."""
import os
import uuid
from typing import Optional

from flask import current_app

REL_PREFIX = "uploads/products/"  # stored in DB, relative to /static/


def _sniff_extension(head: bytes) -> Optional[str]:
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def validate_image(file_storage) -> Optional[str]:
    """Return an Arabic error message, or None when there is no file or the file is valid."""
    if file_storage is None or not file_storage.filename:
        return None

    extension = os.path.splitext(file_storage.filename)[1].lstrip(".").lower()
    if extension not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return "صيغة الصورة غير مدعومة (المسموح: JPG, PNG, WEBP)."

    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    max_bytes = current_app.config["MAX_IMAGE_BYTES"]
    if size == 0:
        return "ملف الصورة فارغ."
    if size > max_bytes:
        return f"حجم الصورة يتجاوز {max_bytes // (1024 * 1024)} ميجابايت."

    head = stream.read(12)
    stream.seek(0)
    if _sniff_extension(head) is None:
        return "الملف ليس صورة صالحة."
    return None


def save_image(file_storage) -> str:
    """Save an already-validated image under a random name and return its relative path."""
    head = file_storage.stream.read(12)
    file_storage.stream.seek(0)
    extension = _sniff_extension(head)
    if extension is None:
        raise ValueError("Unsupported image content.")
    filename = f"{uuid.uuid4().hex}.{extension}"
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
    return REL_PREFIX + filename


def delete_image(relative_path: Optional[str]) -> None:
    """Delete an uploaded file; ignores anything that isn't inside our upload folder."""
    if not relative_path or not relative_path.startswith(REL_PREFIX):
        return
    filename = os.path.basename(relative_path)
    try:
        os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
    except OSError:
        pass