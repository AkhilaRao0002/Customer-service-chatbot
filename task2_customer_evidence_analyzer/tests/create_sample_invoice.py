
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Save the sample image in the data folder
OUTPUT_PATH = Path("data/sample_invoice.png")
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

# Create a white invoice image
image = Image.new("RGB", (1000, 550), "white")
draw = ImageDraw.Draw(image)

# Use a readable font
try:
    font = ImageFont.truetype("arial.ttf", 28)
    title_font = ImageFont.truetype("arial.ttf", 38)
except OSError:
    font = ImageFont.load_default()
    title_font = font

# Invoice content
draw.text((40, 30), "CUSTOMER INVOICE", fill="black", font=title_font)
draw.line((40, 90, 950, 90), fill="black", width=2)

invoice_lines = [
    "Order ID: ORD-12345",
    "Date: 2026-10-22",
    "Product: Wireless Mouse",
    "Amount: INR 1499.00",
    "Error Code: E204",
]

y_position = 130

for line in invoice_lines:
    draw.text((50, y_position), line, fill="black", font=font)
    y_position += 65

image.save(OUTPUT_PATH)

print(f"Sample invoice created successfully: {OUTPUT_PATH.resolve()}")
