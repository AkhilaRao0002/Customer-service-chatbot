
from pathlib import Path
import shutil
import subprocess
import tempfile

from pypdf import PdfReader
from docx import Document
import openpyxl
import xlrd


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension in {".txt", ".md"}:
        return path.read_text(encoding="utf-8-sig")

    elif extension == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    elif extension == ".docx":
        document = Document(str(path))
        parts = [paragraph.text for paragraph in document.paragraphs]

        # Include text inside Word tables too.
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))

        return "\n".join(parts)

    elif extension == ".doc":
        # Legacy .doc files need conversion to .docx.
        # Microsoft Word must be installed for this conversion.
        try:
            import win32com.client
        except ImportError as exc:
            raise ValueError(
                "Reading .doc files requires Microsoft Word and "
                "the pywin32 package. Install pywin32 or convert "
                "the file to .docx."
            ) from exc

        with tempfile.TemporaryDirectory() as temp_dir:
            word = None
            document = None
            try:
                word = win32com.client.DispatchEx("Word.Application")
                word.Visible = False
                output_path = Path(temp_dir) / f"{path.stem}.docx"

                document = word.Documents.Open(str(path.resolve()))
                document.SaveAs2(str(output_path), FileFormat=16)
                document.Close()
                document = None

                return extract_text(str(output_path))
            except Exception as exc:
                raise ValueError(
                    f"Could not convert legacy Word file: {exc}"
                ) from exc
            finally:
                if document is not None:
                    document.Close(False)
                if word is not None:
                    word.Quit()

    elif extension == ".xlsx":
        workbook = openpyxl.load_workbook(
            path, read_only=True, data_only=True
        )
        try:
            parts = []
            for sheet in workbook.worksheets:
                parts.append(f"Sheet: {sheet.title}")
                for row in sheet.iter_rows(values_only=True):
                    values = [
                        str(value) for value in row if value is not None
                    ]
                    if values:
                        parts.append(" | ".join(values))
            return "\n".join(parts)
        finally:
            workbook.close()

    elif extension == ".xls":
        workbook = xlrd.open_workbook(str(path))
        parts = []
        for sheet in workbook.sheets():
            parts.append(f"Sheet: {sheet.name}")
            for row_index in range(sheet.nrows):
                values = [
                    str(value)
                    for value in sheet.row_values(row_index)
                    if value not in ("", None)
                ]
                if values:
                    parts.append(" | ".join(values))
        return "\n".join(parts)

    else:
        raise ValueError(f"Unsupported file type: {extension}")
