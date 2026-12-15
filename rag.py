import io
import base64
from pathlib import Path

from PIL import Image
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app import vectorstore, text_llm, groq_client, VISION_MODEL


# get the top 5 matching chunks from pinecone
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# text only rag chain

prompt = ChatPromptTemplate.from_template("""You are an assistant that answers questions about the NovaCore Systems FY2026 company report.

Rules:
1. Use ONLY the context below. Do not use outside knowledge or guess.
2. If the answer is not in the context, say exactly: "I could not find that information in the report."
3. For numbers (revenue, profit, growth, dates), copy the exact value and unit from the context. Do not round or recalculate unless asked.
4. If the question needs several pieces of context, combine them, but do not invent connections that are not stated.
5. Start with the direct answer in 1-2 sentences, then add supporting details if useful.


Context:
{context}

Question:
{question}

Answer:""")

text_rag_chain = prompt | text_llm | StrOutputParser()


# join the retrieved chunks into one string
def format_context(docs):
    parts = []
    for doc in docs:
        page = doc.metadata.get("page")
        modality = doc.metadata.get("modality")
        parts.append(f"[Page {page} | {modality}]\n{doc.page_content}")
    return "\n\n".join(parts)


# smaller version of the image so the request stays under the groq token limit
def small_image_uri(image_path):
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((800, 800))

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=80)

    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return "data:image/jpeg;base64," + encoded


# used when a chart / image was retrieved, sends the image to the vision model
def answer_with_vision(question, context, image_paths):
    text = f"""You answer questions about the NovaCore Systems FY2026 company report.
Use only the context and the attached image. Mention page numbers.
If the answer is not available, say you could not find it.

Context:
{context}

Question:
{question}"""

    content = [{"type": "text", "text": text}]

    # only the best matching image, more than one makes the request too big
    for path in image_paths[:1]:
        content.append({
            "type": "image_url",
            "image_url": {"url": small_image_uri(path)},
        })

    response = groq_client.chat.completions.create(
        model=VISION_MODEL,
        messages=[{"role": "user", "content": content}],
        temperature=0,
        max_completion_tokens=600,
    )

    return response.choices[0].message.content.strip()


def ask_rag(question):
    docs = retriever.invoke(question)
    context = format_context(docs)
    context = context[:6000]   # keep the request small

    # collect image paths of retrieved visual chunks
    image_paths = []
    for doc in docs:
        if doc.metadata.get("modality") == "visual":
            path = doc.metadata.get("image_path")
            if path and Path(path).exists():
                image_paths.append(path)

    if image_paths:
        try:
            answer = answer_with_vision(question, context, image_paths)
        except Exception as e:
            # vision failed (token limit etc), the chart summary is already in the context
            print("Vision failed, using text only:", e)
            answer = text_rag_chain.invoke({"context": context, "question": question})
    else:
        answer = text_rag_chain.invoke({"context": context, "question": question})

    return {"answer": answer, "documents": docs, "image_paths": image_paths}


# # ask questions in the terminal
# while True:
#     question = input("\nAsk a question (type exit to stop): ")

#     if question.strip().lower() == "exit":
#         break

#     result = ask_rag(question)

#     print("\nAnswer:")
#     print(result["answer"])

#     print("\nSources:")
#     for doc in result["documents"]:
#         print("Page", doc.metadata.get("page"), "|", doc.metadata.get("modality"))















# from pathlib import Path
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_core.output_parsers import StrOutputParser

# from app import vectorstore, text_llm, groq_client, VISION_MODEL
# from pdf_utils import image_to_data_uri



# # get the top 5 matching chunks from pinecone
# retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# # text only rag chain

# prompt = ChatPromptTemplate.from_template("""You are an assistant that answers questions about the NovaCore Systems FY2026 company report.

# Rules:
# 1. Use ONLY the context below. Do not use outside knowledge or guess.
# 2. If the answer is not in the context, say exactly: "I could not find that information in the report."
# 3. For numbers (revenue, profit, growth, dates), copy the exact value and unit from the context. Do not round or recalculate unless asked.
# 4. If the question needs several pieces of context, combine them, but do not invent connections that are not stated.
# 5. Start with the direct answer in 1-2 sentences, then add supporting details if useful.


# Context:
# {context}

# Question:
# {question}

# Answer:""")

# text_rag_chain = prompt | text_llm | StrOutputParser()

# # join the retrieved chunks into one string
# def format_context(docs):
#     parts = []
#     for doc in docs:
#         page = doc.metadata.get("page")
#         modality = doc.metadata.get("modality")
#         parts.append(f"[Page {page} | {modality}]\n{doc.page_content}")
#     return "\n\n".join(parts)


# # used when a chart / image was retrieved, sends the images to the vision model
# def answer_with_vision(question, context, image_paths):
#     text = f"""You answer questions about the NovaCore Systems FY2026 company report.
# Use only the context and the attached images. Mention page numbers.
# If the answer is not available, say you could not find it.

# Context:
# {context}

# Question:
# {question}"""

#     content = [{"type": "text", "text": text}]

#     for path in image_paths[:3]:
#         content.append({
#             "type": "image_url",
#             "image_url": {"url": image_to_data_uri(path)},
#         })

#     response = groq_client.chat.completions.create(
#         model=VISION_MODEL,
#         messages=[{"role": "user", "content": content}],
#         temperature=0,
#         max_completion_tokens=900,
#     )

#     return response.choices[0].message.content.strip()


# def ask_rag(question):
#     docs = retriever.invoke(question)
#     context = format_context(docs)

#     # collect image paths of retrieved visual chunks
#     image_paths = []
#     for doc in docs:
#         if doc.metadata.get("modality") == "visual":
#             path = doc.metadata.get("image_path")
#             if path and Path(path).exists():
#                 image_paths.append(path)

#     if image_paths:
#         answer = answer_with_vision(question, context, image_paths)
#     else:
#         answer = text_rag_chain.invoke({"context": context, "question": question})

#     return {"answer": answer, "documents": docs, "image_paths": image_paths}


# # ask questions in the terminal
# while True:
#     question = input("\nAsk a question (type exit to stop): ")

#     if question.strip().lower() == "exit":
#         break

#     result = ask_rag(question)

#     print("\nAnswer:")
#     print(result["answer"])

#     print("\nSources:")
#     for doc in result["documents"]:
#         print("Page", doc.metadata.get("page"), "|", doc.metadata.get("modality"))