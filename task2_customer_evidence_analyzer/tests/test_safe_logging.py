
import logging

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app


def test_customer_message_is_not_written_to_application_logs(
    tmp_path, caplog
):
    image_path = tmp_path / "invoice.png"

    image = Image.new("RGB", (800, 300), "white")
    draw = ImageDraw.Draw(image)

    lines = [
        "INVOICE",
        "Order ID: ORD-12345",
        "Date: 2026-10-22",
        "Product: Wireless Mouse",
        "Amount: INR 1499.00",
        "Error Code: E204",
    ]

    y = 15
    for line in lines:
        draw.text((15, y), line, fill="black")
        y += 40

    image.save(image_path)

    private_marker = "PRIVATE_CUSTOMER_TEXT_7F91"

    with TestClient(app) as client:
        with caplog.at_level(logging.INFO):
            with image_path.open("rb") as image_file:
                response = client.post(
                    "/evidence/analyze",
                    data={
                        "message": (
                            "Order ID: ORD-12345. "
                            "Date: 2026-10-22. "
                            "Product: Wireless Mouse. "
                            "Amount: INR 1499.00. "
                            "Error Code: E204. "
                            + private_marker
                        )
                    },
                    files={
                        "file": (
                            "invoice.png",
                            image_file,
                            "image/png",
                        )
                    },
                )

    assert response.status_code == 200, response.text
    assert private_marker not in caplog.text
    assert "evidence_event=analysis_completed" in caplog.text
