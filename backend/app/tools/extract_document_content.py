from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}


def extract_document_content(file_name: str, file_bytes: bytes, enable_ocr: bool = True) -> tuple[str, str, list[str], bool]:
    """
    Tool 1:
    Receives a file and extracts base text or a content description.
    Returns: (base_text, content_description, warnings, success).
    """
    warnings: list[str] = []
    extension = Path(file_name).suffix.lower()

    if extension == ".pdf":
        try:
            reader = PdfReader(BytesIO(file_bytes))
            chunks: list[str] = []
            for page in reader.pages:
                text = (page.extract_text() or "").strip()
                if text:
                    chunks.append(text)

            content = "\n\n".join(chunks).strip()
            if not content:
                warnings.append("The PDF has no selectable text.")
                return "", "PDF detected but no selectable text was found.", warnings, False
            return content, "PDF detected and selectable text was extracted.", warnings, True
        except Exception as exc:
            warnings.append(f"PDF extraction failed: {exc}")
            return "", "PDF detected but extraction failed.", warnings, False

    if extension in IMAGE_EXTENSIONS:
        if not enable_ocr:
            warnings.append("OCR is disabled in server configuration.")
            return "", "Image detected but OCR is disabled.", warnings, False

        try:
            from PIL import Image
            import pytesseract
        except Exception:
            warnings.append("OCR dependencies are not installed (Pillow/pytesseract).")
            return "", "Image detected but OCR dependencies are missing.", warnings, False

        try:
            image = Image.open(BytesIO(file_bytes))
            text = (pytesseract.image_to_string(image, lang="eng+spa") or "").strip()
            if not text:
                warnings.append("No readable text was detected in the image.")
                return "", "Image processed but OCR found no readable text.", warnings, False
            return text, "Image processed and OCR extracted text.", warnings, True
        except Exception as exc:
            warnings.append(f"OCR failed: {exc}")
            return "", "Image detected but OCR processing failed.", warnings, False

    warnings.append(f"Unsupported file extension: {extension or '[none]'}")
    return "", "Unsupported file extension.", warnings, False
