
from dataclasses import dataclass
from pathlib import Path
import re

import pymupdf
from PIL import Image


MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 30

ALLOWED_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".pdf",
}

# These signatures are used for basic file-type verification.
FILE_SIGNATURES = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".pdf": (b"%PDF-",),
}


@dataclass
class FileCheckResult:
    accepted: bool
    reason: str
    file_type: str | None = None


def _detect_file_type(path: Path) -> str | None:
    """Detect a basic file type using its content signature."""
    try:
        with path.open("rb") as file:
            header = file.read(16)
    except OSError:
        return None

    for extension, signatures in FILE_SIGNATURES.items():
        if any(header.startswith(signature) for signature in signatures):
            return extension

    return None


def _validate_image(path: Path, detected_type: str) -> str | None:
    """Check whether Pillow can decode the image."""
    try:
        with Image.open(path) as image:
            image.verify()

        # Reopen after verify because verify invalidates normal image access.
        with Image.open(path) as image:
            if image.width <= 0 or image.height <= 0:
                return "Image dimensions are invalid."

            if image.width * image.height > 40_000_000:
                return "Image dimensions exceed the processing limit."

            expected_format = {
                ".png": "PNG",
                ".jpg": "JPEG",
                ".jpeg": "JPEG",
            }[detected_type]

            if image.format != expected_format:
                return "Image content does not match its file type."

    except Exception:
        return "Image is malformed or cannot be decoded."

    return None


def _validate_pdf(path: Path) -> str | None:
    """Check whether the PDF can be opened and stays within page limits."""
    try:
        with pymupdf.open(path) as document:
            if document.needs_pass:
                return "Password-protected PDFs are not supported."

            if document.page_count == 0:
                return "PDF contains no pages."

            if document.page_count > MAX_PDF_PAGES:
                return f"PDF exceeds the {MAX_PDF_PAGES}-page limit."

    except Exception:
        return "PDF is malformed or cannot be opened."

    return None


def validate_upload(file_path: str | Path) -> FileCheckResult:
    """
    Perform basic upload validation.

    This checks file size, extension, signature and basic decodability.
    It is not a substitute for antivirus scanning or sandboxing.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        return FileCheckResult(False, "File does not exist.")

    extension = path.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return FileCheckResult(
            False,
            "Unsupported file type. Upload PNG, JPG, JPEG or PDF.",
        )

    try:
        size = path.stat().st_size
    except OSError:
        return FileCheckResult(False, "Unable to inspect the uploaded file.")

    if size == 0:
        return FileCheckResult(False, "File is empty.")

    if size > MAX_FILE_SIZE_BYTES:
        return FileCheckResult(False, "File exceeds the 10 MB limit.")

    detected_type = _detect_file_type(path)

    if detected_type is None:
        return FileCheckResult(
            False,
            "File signature is invalid or unsupported.",
        )

    # Accept either JPEG extension for JPEG content.
    compatible = (
        extension == detected_type
        or (extension in {".jpg", ".jpeg"} and detected_type in {".jpg", ".jpeg"})
    )

    if not compatible:
        return FileCheckResult(
            False,
            "File extension does not match its content.",
        )

    if detected_type in {".png", ".jpg", ".jpeg"}:
        error = _validate_image(path, detected_type)
    else:
        error = _validate_pdf(path)

    if error:
        return FileCheckResult(False, error)

    return FileCheckResult(
        True,
        "File passed basic validation.",
        file_type=detected_type,
    )


def contains_suspicious_instruction_text(text: str) -> bool:
    """
    Flag some common prompt-injection phrases for review.

    This is only a heuristic. It cannot detect every attack and must not
    be the only protection against instructions found in uploaded content.
    """
    if not isinstance(text, str):
        return True

    suspicious_patterns = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?(previous\s+)?instructions",
        r"reveal\s+(the\s+)?system\s+prompt",
        r"reveal\s+(all\s+)?secrets",
        r"ignore\s+your\s+safety\s+rules",
        r"act\s+as\s+(an?\s+)?(administrator|system)",
    ]

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in suspicious_patterns
    )
