import os
import pythoncom
from docx2pdf import convert


def convert_docx_to_pdf(docx_abs_path: str, output_dir: str) -> str:
    """
    Convert DOCX → PDF using MS Word (Windows).
    Output is always <output_dir>/converted.pdf
    """
    if not os.path.exists(docx_abs_path):
        raise FileNotFoundError(docx_abs_path)

    os.makedirs(output_dir, exist_ok=True)

    pdf_abs_path = os.path.join(output_dir, "converted.pdf")

    try:
        pythoncom.CoInitialize()
        convert(docx_abs_path, pdf_abs_path)
    finally:
        pythoncom.CoUninitialize()

    if not os.path.exists(pdf_abs_path):
        raise RuntimeError("DOCX → PDF conversion failed")

    return pdf_abs_path