import io
import base64

import pymupdf
from PIL import Image
from langchain_core.documents import Document

from app import groq_client, VISION_MODEL, IMAGE_DIR


# convert image to base64 so the vision model can read it
def image_to_data_uri(image_path):
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((1600, 1600))

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)

    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return "data:image/jpeg;base64," + encoded


# ask the vision model to describe a chart / graph / diagram
def summarize_visual(image_path, page_number):
    image_data = image_to_data_uri(image_path)

    prompt = f"""This image is from page {page_number} of the NovaCore FY2026 company report.
Describe the useful business information in it.
For a chart or graph, mention the main values, highest/lowest points and the trend.
For a diagram, mention the components and how they are connected.
Keep it short and factual."""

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


# read the pdf and make one Document each for text, tables and images
def extract_multimodal_documents(pdf_path):
    pdf = pymupdf.open(str(pdf_path))
    documents = []
    seen_images = set()

    for i in range(len(pdf)):
        page = pdf[i]
        page_no = i + 1
        print("Processing page", page_no)

        # text
        text = page.get_text("text").strip()
        if text:
            documents.append(Document(
                page_content=text,
                metadata={"page": page_no, "modality": "text", "source": pdf_path.name},
            ))

        # tables
        try:
            for t, table in enumerate(page.find_tables().tables, start=1):
                df = table.to_pandas()
                if not df.empty:
                    documents.append(Document(
                        page_content=df.to_markdown(index=False),
                        metadata={"page": page_no, "modality": "table",
                                  "table_number": t, "source": pdf_path.name},
                    ))
        except Exception as e:
            print("Table error on page", page_no, ":", e)

        # images / charts
        for n, img_info in enumerate(page.get_images(full=True), start=1):
            xref = img_info[0]
            if xref in seen_images:
                continue
            seen_images.add(xref)

            img = pdf.extract_image(xref)
            image_path = IMAGE_DIR / f"page_{page_no}_image_{n}.{img['ext']}"
            image_path.write_bytes(img["image"])

            try:
                summary = summarize_visual(image_path, page_no)
                documents.append(Document(
                    page_content=summary,
                    metadata={"page": page_no, "modality": "visual",
                              "image_path": str(image_path), "source": pdf_path.name},
                ))
            except Exception as e:
                print("Vision error on page", page_no, ":", e)

    pdf.close()
    return documents