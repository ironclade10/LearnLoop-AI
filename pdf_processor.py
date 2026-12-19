
import pymupdf


def extract_pdf_text(file_path):
    """
    Extract readable text from a PDF document.
    """

    try:
        with pymupdf.open(file_path) as document:

            if document.is_encrypted:
                raise ValueError(
                    "This PDF is password-protected."
                )

            if document.page_count == 0:
                raise ValueError(
                    "This PDF contains no pages."
                )

            extracted_pages = []

            for page_number, page in enumerate(document, start=1):
                page_text = page.get_text("text")

                if page_text.strip():
                    extracted_pages.append(
                        f"\n--- Page {page_number} ---\n{page_text}"
                    )

            full_text = "\n".join(extracted_pages).strip()

            if not full_text:
                raise ValueError(
                    "No readable text found. This may be a scanned PDF."
                )

            return {
                "text": full_text,
                "page_count": document.page_count,
                "character_count": len(full_text)
            }

    except (pymupdf.FileDataError, pymupdf.EmptyFileError):
        raise ValueError("The uploaded file is not a valid PDF.")
