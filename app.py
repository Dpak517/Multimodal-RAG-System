import os
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from pinecone import Pinecone, ServerlessSpec
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore


# 1. Keys (stored in the .env file, not in the code)
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

assert GROQ_API_KEY, "GROQ_API_KEY missing in .env"
assert PINECONE_API_KEY, "PINECONE_API_KEY missing in .env"


# 2. PDF and model configuration

PDF_PATH = Path("NovaCore_Multimodal_Company_Report_2026.pdf")

TEXT_MODEL = "openai/gpt-oss-20b"
VISION_MODEL = "qwen/qwen3.8-27b"   # check this exact id in the Groq console
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

PINECONE_INDEX_NAME = "novacore-multimodal-rag"
PINECONE_NAMESPACE = "fy2026-demo"

IMAGE_DIR = Path("novacore_extracted_images")
IMAGE_DIR.mkdir(exist_ok=True)


# 3. Groq clients
groq_client = Groq(api_key=GROQ_API_KEY)

text_llm = ChatGroq(
    model=TEXT_MODEL,
    temperature=0,
)


# 4. Embeddings
embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    encode_kwargs={"normalize_embeddings": True},
)

# Detect the vector dimension automatically
EMBEDDING_DIMENSION = len(embeddings.embed_query("dimension check"))


# 5. Pinecone serverless index

pc = Pinecone(api_key=PINECONE_API_KEY)

if not pc.has_index(PINECONE_INDEX_NAME):
    print("Creating Pinecone index...")

    pc.create_index(
        name=PINECONE_INDEX_NAME,
        dimension=EMBEDDING_DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )

    while not pc.describe_index(PINECONE_INDEX_NAME).status["ready"]:
        print("Waiting for index...")
        time.sleep(2)

    print("Index created successfully!")

index = pc.Index(PINECONE_INDEX_NAME)

# 6. LangChain vector store
vectorstore = PineconeVectorStore(
    index=index,
    embedding=embeddings,
    namespace=PINECONE_NAMESPACE,
)

print("App setup ready.")