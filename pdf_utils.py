import io
import base64
from pathlib import Path

import pymupdf
import pandas as pd
from PIL import Image

from langchain_core.documents import Document

from app import (
    groq_client,
    VISION_MODEL,
    IMAGE_DIR,
    PDF_PATH,
    PINECONE_NAMESPACE,
    index,
    vectorstore,
)


# ----------------------------------------------------
# 5. Image to base64
# ----------------------------------------------------
def image_to_data_uri(image_path):
    image_path = Path(image_path)

    with Image.open(image_path) as img:
        img = img.convert("RGB")
        img.thumbnail((1600, 1600))

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)

    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


# ----------------------------------------------------
# 6. Summarize charts and graphs
# ----------------------------------------------------
def summarize_visual(image_path, page_number):
    image_data = image_to_data_uri(image_path)

    prompt = f"""
This visual was extracted from page {page_number} of the NovaCore FY2026 company report.

Describe the useful business information visible in the visual.

If it is a chart or graph:
- mention important values
- mention highest/lowest values
- mention the main trend

If it is a diagram:
- identify important components
- explain the flow or relationships

If it is a normal business image:
- describe the useful factual information

Keep the description concise and factual.
"""

    response = groq_client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_data}},
                ],
            }
        ],
        temperature=0,
        max_completion_tokens=500,
    )

    return response.choices[0].message.content.strip()


# ----------------------------------------------------
# 7. Extract text, tables, graphs from the PDF
# ----------------------------------------------------
def extract_multimodal_documents(pdf_path):
    pdf = pymupdf.open(str(pdf_path))

    documents = []
    extracted_xrefs = set()

    for page_index in range(len(pdf)):
        page = pdf[page_index]
        page_number = page_index + 1

        print(f"Processing page {page_number}...")

        # 1. TEXT
        text = page.get_text("text").strip()

        if text:
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "page": page_number,
                        "modality": "text",
                        "source": pdf_path.name,
                    },
                )
            )

        # 2. TABLES
        try:
            tables = page.find_tables().tables

            for table_number, table in enumerate(tables, start=1):
                df = table.to_pandas()

                if not df.empty:
                    documents.append(
                        Document(
                            page_content=df.to_markdown(index=False),
                            metadata={
                                "page": page_number,
                                "modality": "table",
                                "table_number": table_number,
                                "source": pdf_path.name,
                            },
                        )
                    )

        except Exception as error:
            print("Table extraction warning:", error)

        # 3. IMAGES / CHARTS / DIAGRAMS
        for image_number, image_info in enumerate(
            page.get_images(full=True), start=1
        ):
            xref = image_info[0]

            # skip the same embedded image if it appears again
            if xref in extracted_xrefs:
                continue

            extracted_xrefs.add(xref)

            image_data = pdf.extract_image(xref)
            image_path = (
                IMAGE_DIR
                / f"page_{page_number}_image_{image_number}.{image_data['ext']}"
            )
            image_path.write_bytes(image_data["image"])

            try:
                summary = summarize_visual(image_path, page_number)

                documents.append(
                    Document(
                        page_content=summary,
                        metadata={
                            "page": page_number,
                            "modality": "visual",
                            "image_path": str(image_path),
                            "source": pdf_path.name,
                        },
                    )
                )

            except Exception as error:
                print(f"Vision warning on page {page_number}:", error)

    pdf.close()
    return documents


# ----------------------------------------------------
# 8-12. Run this file once to build the Pinecone data:
#       python pdf_utils.py
# ----------------------------------------------------
if __name__ == "__main__":
    assert PDF_PATH.exists(), (
        "PDF not found. Keep NovaCore_Multimodal_Company_Report_2026.pdf "
        "in the same folder as this file."
    )

    documents = extract_multimodal_documents(PDF_PATH)
    print("\nTotal LangChain documents:", len(documents))

    # Inspect extracted content
    rows = []
    for doc in documents:
        rows.append(
            {
                "page": doc.metadata["page"],
                "modality": doc.metadata["modality"],
                "preview": doc.page_content[:140].replace("\n", " "),
            }
        )

    summary_df = pd.DataFrame(rows)
    print(summary_df)
    print("\nDocuments by modality:")
    print(summary_df["modality"].value_counts())

    # Clean the demo namespace
    try:
        index.delete(delete_all=True, namespace=PINECONE_NAMESPACE)
        print("Cleared namespace:", PINECONE_NAMESPACE)
    except Exception as error:
        print("Namespace was probably empty. Continuing...", error)

    # Store in Pinecone
    vectorstore.add_documents(documents)
    print("Documents uploaded to Pinecone!")