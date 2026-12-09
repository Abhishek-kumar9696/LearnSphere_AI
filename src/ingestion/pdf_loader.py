
import fitz
from langchain_core.documents import Document


def load_pdf(file_bytes: bytes, filename: str) -> list[Document]:
    if not file_bytes:
        raise ValueError("The uploaded PDF is empty.")

    if not file_bytes.startswith(b"%PDF-"):
        raise ValueError("The uploaded file is not a valid PDF.")

    documents = []

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            for page_number, page in enumerate(pdf):
                text = page.get_text("text").strip()

                if not text:
                    continue

                documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "source": filename,
                            "source_type": "pdf",
                            "page": page_number + 1,
                        },
                    )
                )

    except fitz.FileDataError as error:
        raise ValueError("Unable to read this PDF.") from error

    if not documents:
        raise ValueError(
            "No readable text found. The PDF may be scanned."
        )

    return documents
