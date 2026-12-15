# app.py
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
import shutil
import os

from rag import ask_rag
from new_pdf_upload import index_pdf

app = FastAPI(title="Multimodal RAG")


class Question(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "Multimodal RAG API is running"}


@app.post("/upload")
def upload(file: UploadFile = File(...)):
    os.makedirs("uploads", exist_ok=True)
    path = os.path.join("uploads", file.filename)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    index_pdf(path)
    return {"status": "indexed", "filename": file.filename}


@app.post("/ask")
def ask(body: Question):
    result = ask_rag(body.question)

    sources = []
    for doc in result["documents"]:
        sources.append({
            "page": doc.metadata.get("page"),
            "modality": doc.metadata.get("modality"),
        })

    return {
        "answer": result["answer"],
        "sources": sources,
        "image_paths": result["image_paths"],
    }