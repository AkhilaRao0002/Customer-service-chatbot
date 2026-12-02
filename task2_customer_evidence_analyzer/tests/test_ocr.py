
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from app.ocr import extract_text


def main():
    # Create a temporary fake invoice for testing.
    with TemporaryDirectory() as temp_dir:
        image_path = Path(temp_dir) / "sample_invoice.png"

        image = Image.new("RGB", (1000, 450), "white")
        draw = ImageDraw.Draw(image)

        invoice_lines = [
            "INVOICE",
            "Order ID: ORD-12345",
            "Date: 2026-10-22",
            "Product: Wireless Mouse",
            "Amount: INR 1499.00",
            "Error Code: E204",
        ]

        y_position = 35

        for line in invoice_lines:
            draw.text(
                (40, y_position),
                line,
                fill="black",
                font_size=32,
            )
            y_position += 65

        image.save(image_path)

        # Run the real OCR function.
        extracted_text = extract_text(image_path)

        print("\n--- OCR RESULT ---")
        print(extracted_text)

        # Check that important values were detected.
        expected_values = [
            "ORD-12345",
            "2026-10-22",
            "Wireless Mouse",
            "1499.00",
            "E204",
        ]

        missing_values = [
            value
            for value in expected_values
            if value not in extracted_text
        ]

        if missing_values:
            raise AssertionError(
                f"OCR did not detect these expected values: "
                f"{missing_values}"
            )

        print("\nPASS: All expected invoice values were detected.")


if __name__ == "__main__":
    main()
