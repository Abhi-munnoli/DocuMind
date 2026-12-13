from __future__ import annotations

import io
import shutil
from dataclasses import dataclass
from pathlib import Path


class ExtractionError(Exception):
    pass


class OptionalDependencyError(ExtractionError):
    pass


@dataclass(frozen=True)
class PageText:
    page: int
    text: str


def extract_document(path: Path, *, tesseract_cmd: str | None = None, ocr_enabled: bool = True) -> list[PageText]:
    extension = path.suffix.lower()
    if extension == ".txt":
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
        return [PageText(1, text)]
    if extension == ".docx":
        try:
            from docx import Document as WordDocument
            from docx.table import Table
            from docx.text.paragraph import Paragraph
        except ImportError as exc:
            raise OptionalDependencyError("DOCX extraction requires python-docx.") from exc
        try:
            document = WordDocument(io.BytesIO(path.read_bytes()))
            blocks: list[str] = []
            for block in document.element.body.iterchildren():
                if block.tag.endswith("}p"):
                    value = Paragraph(block, document).text.strip()
                    if value:
                        blocks.append(value)
                elif block.tag.endswith("}tbl"):
                    table = Table(block, document)
                    for row in table.rows:
                        cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if cells:
                            blocks.append(" | ".join(cells))
            text = "\n".join(blocks)
        except Exception as exc:
            raise ExtractionError("The DOCX document could not be read.") from exc
        return [PageText(1, text)]
    if extension != ".pdf":
        raise ExtractionError("Unsupported document type.")
    try:
        import pymupdf
    except ImportError as exc:
        raise OptionalDependencyError("PDF extraction requires PyMuPDF.") from exc

    ocr_module = None
    resolved_tesseract = (tesseract_cmd or shutil.which("tesseract")) if ocr_enabled else None
    if resolved_tesseract:
        try:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = resolved_tesseract
            ocr_module = pytesseract
        except ImportError:
            ocr_module = None

    pages: list[PageText] = []
    try:
        with pymupdf.open(str(path)) as pdf:
            for number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()
                if not text and ocr_module is not None:
                    from PIL import Image

                    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
                    image = Image.open(io.BytesIO(pixmap.tobytes("png")))
                    text = ocr_module.image_to_string(image).strip()
                pages.append(PageText(number, text))
    except Exception as exc:
        raise ExtractionError("The PDF document could not be read.") from exc
    if not pages:
        raise ExtractionError("The PDF contains no pages.")
    return pages


def validate_upload(filename: str, content: bytes) -> tuple[str, str]:
    extension = Path(filename).suffix.lower()
    accepted = {".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".txt": "text/plain"}
    if extension not in accepted:
        raise ValueError("Only PDF, DOCX, and TXT files are supported.")
    if not content:
        raise ValueError("The uploaded file is empty.")
    if extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise ValueError("The file does not appear to be a valid PDF.")
    if extension == ".docx":
        import zipfile

        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                entries = archive.infolist()
                if (
                    len(entries) > 10_000
                    or sum(item.file_size for item in entries) > 250 * 1024 * 1024
                    or "[Content_Types].xml" not in archive.namelist()
                    or "word/document.xml" not in archive.namelist()
                ):
                    raise ValueError("The file does not appear to be a valid DOCX.")
        except (zipfile.BadZipFile, OSError):
            raise ValueError("The file does not appear to be a valid DOCX.")
    if extension == ".txt":
        try:
            content.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                content.decode("cp1252")
            except UnicodeDecodeError as exc:
                raise ValueError("The text file encoding is not supported.") from exc
    return accepted[extension], extension
