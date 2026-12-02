
from pathlib import Path
import cv2
import pymupdf
import pytesseract
from PIL import Image, ImageOps


# Update this path if Tesseract is installed somewhere else.
TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

SUPPORTED_IMAGE_TYPES = {".png", ".jpg", ".jpeg"}
SUPPORTED_PDF_TYPE = ".pdf"

# Render scanned PDF pages at a readable resolution.
PDF_RENDER_SCALE = 2

def is_image_blurry(
    image_path: str | Path,
    threshold: float = 50.0,
) -> bool:
    """Estimate whether an image is too blurry for reliable OCR."""
    path = Path(image_path)

    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")

    image = cv2.imread(str(path))

    if image is None:
        raise ValueError("The image could not be decoded.")

    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    sharpness = cv2.Laplacian(
        grayscale,
        cv2.CV_64F,
    ).var()

    return sharpness < threshold

def configure_tesseract() -> None:
    """Configure Python to use the installed Tesseract executable."""
    if not TESSERACT_PATH.is_file():
        raise FileNotFoundError(
            f"Tesseract executable not found: {TESSERACT_PATH}"
        )

    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)


def extract_text_from_image(image_path: str | Path) -> str:
    """Extract visible text from an image."""
    path = Path(image_path)

    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")

    if path.suffix.lower() not in SUPPORTED_IMAGE_TYPES:
        raise ValueError(f"Unsupported image format: {path.suffix}")

    configure_tesseract()

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")
        text = pytesseract.image_to_string(image)

    return text.strip()


def extract_text_from_pdf(pdf_path: str | Path) -> str:
    """Extract text from a PDF, using OCR for pages without usable text."""
    path = Path(pdf_path)

    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    if path.suffix.lower() != SUPPORTED_PDF_TYPE:
        raise ValueError("Only PDF files are supported by this function.")

    configure_tesseract()
    extracted_pages = []

    with pymupdf.open(path) as document:
        if document.needs_pass:
            raise ValueError("Password-protected PDFs are not supported.")

        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text().strip()

            # Scanned pages often contain little or no selectable text.
            if len(page_text) < 15:
                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(
                        PDF_RENDER_SCALE, PDF_RENDER_SCALE
                    ),
                    alpha=False,
                )

                image = Image.frombytes(
                    "RGB",
                    [pixmap.width, pixmap.height],
                    pixmap.samples,
                )

                page_text = pytesseract.image_to_string(image).strip()

            extracted_pages.append(
                f"--- Page {page_number} ---\n{page_text}"
            )

    return "\n\n".join(extracted_pages).strip()


def extract_text(file_path: str | Path) -> str:
    """Choose the appropriate text extraction method by file extension."""
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension in SUPPORTED_IMAGE_TYPES:
        return extract_text_from_image(path)

    if extension == SUPPORTED_PDF_TYPE:
        return extract_text_from_pdf(path)

    raise ValueError(
        "Unsupported file type. Upload a PNG, JPG, JPEG, or PDF."
    )
