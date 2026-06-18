import os
import shutil
import subprocess
import sys


def convert_docx_to_pdf(docx_abs_path: str, output_dir: str) -> str:
    """Convert DOCX to PDF with Word on Windows or LibreOffice elsewhere."""
    if not os.path.exists(docx_abs_path):
        raise FileNotFoundError(docx_abs_path)

    os.makedirs(output_dir, exist_ok=True)
    pdf_abs_path = os.path.join(output_dir, "converted.pdf")

    if sys.platform == "win32":
        import pythoncom
        from docx2pdf import convert

        try:
            pythoncom.CoInitialize()
            convert(docx_abs_path, pdf_abs_path)
        finally:
            pythoncom.CoUninitialize()
    else:
        libreoffice = shutil.which("libreoffice")
        if not libreoffice:
            raise RuntimeError(
                "DOCX conversion requires LibreOffice on non-Windows systems"
            )

        subprocess.run(
            [
                libreoffice,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                output_dir,
                docx_abs_path,
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        generated_path = os.path.join(
            output_dir,
            f"{os.path.splitext(os.path.basename(docx_abs_path))[0]}.pdf",
        )
        if os.path.exists(generated_path) and generated_path != pdf_abs_path:
            os.replace(generated_path, pdf_abs_path)

    if not os.path.exists(pdf_abs_path):
        raise RuntimeError("DOCX to PDF conversion failed")

    return pdf_abs_path
