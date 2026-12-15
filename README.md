# 📄 Multimodal RAG for PDF Q&A

> A Retrieval-Augmented Generation (RAG) assistant built with LangChain, Pinecone, FastAPI, Streamlit and Groq, answering questions from PDF reports using their **text, tables and charts**.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-RAG-orange)
![LLM](https://img.shields.io/badge/LLM-Groq-purple)
![VectorDB](https://img.shields.io/badge/VectorDB-Pinecone-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📖 Overview

This app answers questions using only the content of a PDF report, instead of relying on an LLM's memory. Text, tables and chart images are extracted from each page. Every chart is summarized into text by a vision model at upload time, and everything is stored in Pinecone for semantic search. The most relevant chunks are passed to an LLM through Groq, which is told to answer strictly from that context and to say so when the answer is not there.

It was built and tested on a sample company report (NovaCore Systems FY2026).

<!-- Optional: add a line with real numbers, for example the pages, chunks and embedding model you used -->

<!-- add a screenshot of the Streamlit app here -->
<!-- ![App screenshot](screenshots/app.png) -->

## ✨ Core Capabilities

- **Multimodal understanding**: answers questions about paragraphs, tables and charts in the same document.
- **Chart summaries at upload time**: each chart image is described once by a vision model (values, highest and lowest points, trend), so charts can be searched like text.
- **Grounded answers**: responses are generated only from the retrieved passages, with page numbers, which reduces hallucination.
- **Safe refusals**: questions that are not in the report (stock price, other companies, future years) get "I could not find that information" instead of a guess.
- **Fallback**: if the vision call fails (for example on a rate limit), the app answers from the text chunks instead of crashing.
- **Built-in evaluation**: `evaluate.py` runs 18 questions against the API and saves a results file.

## ⚙️ How it works

1. **Extraction**: PyMuPDF reads each page and pulls out the text, the tables and the embedded images.
2. **Chart summaries**: each image goes to a vision model once, at upload time, and comes back as a short text summary.
3. **Indexing**: text, tables and chart summaries are stored as chunks in a Pinecone index, with page number and type as metadata.
4. **Answering**: the top 5 chunks are retrieved for a question. If a chart was retrieved, one resized image is sent to the vision model with the context. Otherwise the text model answers.
5. **Interface**: FastAPI serves the `/ask` endpoint and Streamlit is the web page on top of it.

## 🧰 Tech stack

Python, PyMuPDF, LangChain, Pinecone, Groq (text and vision models), FastAPI, Streamlit

## 🗂️ Project structure

```
api.py                  FastAPI app (the /ask endpoint)
app.py                  shared setup: clients, models, vector store
rag.py                  retrieval and answer logic
pdf_utils.py            image and PDF helper functions
pdf_data_extract.py     text, table and image extraction
new_pdf_upload.py       indexing a PDF into Pinecone
streamlit_app.py        the web interface
evaluate.py             evaluation script (18 questions)
evaluation_results.csv  results of the last evaluation run
requirements.txt
.env.example
```

## 🚀 Run it locally

You need Python 3.10 or newer, and free API keys for Groq and Pinecone.

1. Clone the repo and open the folder

```
git clone https://github.com/Dpak517/Multimodal-RAG-System.git
cd Multimodal-RAG-System
```

2. Create a virtual environment and install the packages

```
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac / Linux
pip install -r requirements.txt
```

3. Create a `.env` file (copy `.env.example`) and add your own keys

```
GROQ_API_KEY=your_key_here
PINECONE_API_KEY=your_key_here
```

4. Start the API (terminal 1)

```
uvicorn api:app --reload
```

5. Start the web app (terminal 2, same folder, venv active)

```
streamlit run streamlit_app.py
```

6. Open the link Streamlit prints (usually http://localhost:8501), upload a PDF and ask questions.

## 📊 Evaluation

The app was tested with `evaluate.py`: 18 hand written questions sent to the API. The question types are text (3), table (4), chart (4), cross-modal (2, text + table + chart together) and out-of-scope (5, where the right answer is "I could not find that information").

Answers are checked automatically with keywords, and out-of-scope questions are checked for a "could not find" style answer.

| Run | Questions answered without error | Chart questions answered | Avg response time |
|---|---|---|---|
| First run | 15 / 18 | 1 / 4 | 22.9 s |
| Final run | 18 / 18 | 4 / 4 | 9.8 s |

In the first runs, 3 chart questions failed because the request to the vision model went over Groq's input token limit on the free tier. The fix was to send only one image, resize it to 800 px, cap the context length, and fall back to the text chunks if the vision call still fails.

On the final run, 18 of 18 answers were correct against the document. This is a small test set written by me, so treat it as a sanity check and not as a general accuracy number. Results are in `evaluation_results.csv`.

To run the evaluation yourself, start the API and run `python evaluate.py`. The questions and keywords are written for the NovaCore sample report, so change them if you use another PDF.

## ⚠️ Limitations

- Free-tier Groq limits apply (input tokens per minute), so many questions in a row can hit rate limits.
- Only one chart image is sent to the vision model per question.
- Charts are found only if they are embedded images in the PDF. Charts drawn as vector graphics are not extracted.
- The evaluation set is small (18 questions) and tied to one document.
- It runs locally only. There is no hosted demo.
