
from pdf_processor import extract_pdf_text

pdf_path = input("Enter the path to a PDF: ")

try:
    result = extract_pdf_text(pdf_path)

    print("\nPDF PROCESSED SUCCESSFULLY!")
    print("Pages with text:", result["page_count"])
    print("Characters:", result["character_count"])

    print("\nEXTRACTED TEXT:")
    print(result["text"][:1000])

except Exception as error:
    print("ERROR:", error)