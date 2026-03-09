import os
import pdfplumber
from docx import Document

class TextExtractor:
    @staticmethod
    def extract_text(file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".pdf":
            pages = TextExtractor.extract_pdf_pages(file_path)
            return "\n\n".join(pages)
        elif ext == ".docx":
            return TextExtractor._extract_docx(file_path)
        else:
            raise ValueError("Unsupported file type")

    @staticmethod
    def extract_pdf_pages(file_path: str):
        """
        Returns a list of page texts (one entry per page).
        Used for page_number mapping + frontend PDF navigation.
        """
        pages = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
        return pages

    @staticmethod
    def _extract_docx(file_path: str) -> str:
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])