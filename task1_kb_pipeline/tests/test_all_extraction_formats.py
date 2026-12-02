
from pathlib import Path

import openpyxl
import pytest
from docx import Document
from reportlab.pdfgen import canvas
from app.text_extraction import extract_text


def test_extract_txt_and_markdown(tmp_path):
    for extension in [".txt", ".md"]:
        path = tmp_path / f"sample{extension}"
        path.write_text("LearnSphere course information", encoding="utf-8")

        text = extract_text(str(path))

        assert "LearnSphere" in text


def test_extract_docx(tmp_path):
    path = tmp_path / "sample.docx"

    document = Document()
    document.add_paragraph("LearnSphere course information")
    document.save(path)

    text = extract_text(str(path))

    assert "LearnSphere" in text


def test_extract_xlsx(tmp_path):
    path = tmp_path / "sample.xlsx"

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Course", "Duration"])
    sheet.append(["Python", "8 weeks"])
    workbook.save(path)
    workbook.close()

    text = extract_text(str(path))

    assert "Python" in text
    assert "8 weeks" in text


def test_extract_xls(tmp_path):
    xlwt = pytest.importorskip("xlwt")
    path = tmp_path / "sample.xls"

    workbook = xlwt.Workbook()
    sheet = workbook.add_sheet("Courses")
    sheet.write(0, 0, "Python")
    sheet.write(0, 1, "8 weeks")
    workbook.save(str(path))

    text = extract_text(str(path))

    assert "Python" in text
    assert "8 weeks" in text



def test_extract_pdf(tmp_path):
    path = tmp_path / "sample.pdf"

    # Create a PDF containing actual text.
    pdf = canvas.Canvas(str(path))
    pdf.drawString(50, 750, "LearnSphere PDF extraction test")
    pdf.save()

    # Extract and verify the text.
    text = extract_text(str(path))

    assert "LearnSphere PDF extraction test" in text



def test_reject_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text("sample.pptx")

@pytest.mark.skip(reason="Legacy .doc Word COM automation is unstable in this test environment")
def test_extract_doc(tmp_path):
    import win32com.client

    path = tmp_path / "sample.doc"
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    document = None

    try:
        document = word.Documents.Add()
        document.Content.Text = "LearnSphere legacy Word extraction test"
        document.SaveAs2(str(path.resolve()), FileFormat=0)
        document.Close()
        document = None
    finally:
        if document is not None:
            document.Close(False)
        word.Quit()

    text = extract_text(str(path))

    assert "LearnSphere legacy Word extraction test" in text
