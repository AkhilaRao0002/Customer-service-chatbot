
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from app.ocr import extract_text, is_image_blurry
from app.api.evidence import _analyze_saved_file


def create_blurry_invoice(image_path: Path) -> None:
    """Create a test invoice with intentionally blurred text."""
    image = Image.new("RGB", (1000, 450), "white")
    draw = ImageDraw.Draw(image)

    lines = [
        "INVOICE",
        "Order ID: ORD-12345",
        "Date: 2026-10-22",
        "Product: Wireless Mouse",
        "Amount: INR 1499.00",
    ]

    y_position = 35

    for line in lines:
        draw.text(
            (40, y_position),
            line,
            fill="black",
            font_size=32,
        )
        y_position += 75

    image = image.filter(ImageFilter.GaussianBlur(radius=5))
    image.save(image_path)


def test_blurry_invoice_ocr_does_not_crash(tmp_path):
    image_path = tmp_path / "blurry_invoice.png"
    create_blurry_invoice(image_path)

    extracted_text = extract_text(image_path)

    assert isinstance(extracted_text, str)


def test_blurry_invoice_is_detected(tmp_path):
    image_path = tmp_path / "blurry_invoice.png"
    create_blurry_invoice(image_path)

    assert bool(is_image_blurry(image_path)) is True


def test_blurry_invoice_requests_clearer_image(tmp_path, monkeypatch):
    image_path = tmp_path / "blurry_invoice.png"
    create_blurry_invoice(image_path)

    # Keep OCR output predictable so this test focuses on blur handling.
    monkeypatch.setattr(
        "app.api.evidence.extract_text",
        lambda _: (
            "INVOICE\n"
            "Order ID: ORD-12345\n"
            "Amount: INR 1499.00"
        ),
    )

    result = _analyze_saved_file(
        "Please check my invoice.",
        image_path,
    )

    assert result["ok"] is True

    data = result["data"]

    assert data["status"] == "clarification_required"
    assert data["clarification_required"] is True
    assert "blurry" in data["message"].lower()
    assert "clearer image" in data["message"].lower()
    assert data["matches"] == []
    assert data["conflicts"] == []
