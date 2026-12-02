
from pathlib import Path
import fitz  # PyMuPDF

output_path = Path("data/sample_invoice.pdf")
output_path.parent.mkdir(parents=True, exist_ok=True)

document = fitz.open()
page = document.new_page()

invoice_text = """
CUSTOMER INVOICE

Order ID: ORD-12345
Date: 2026-10-22
Product: Wireless Mouse
Amount: INR 1499.00
Error Code: E204
"""

page.insert_text((60, 70), invoice_text, fontsize=16)
document.save(output_path)
document.close()

print(f"PDF created: {output_path.resolve()}")
