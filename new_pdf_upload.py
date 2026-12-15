import pandas as pd
from pathlib import Path


from app import PINECONE_NAMESPACE, index, vectorstore
from pdf_utils import extract_multimodal_documents


def index_pdf(pdf_path):
    pdf_path=Path(pdf_path)
    documents = extract_multimodal_documents(pdf_path)
    print("Total documents:", len(documents))

    # how many text / table / visual documents we got
    modalities = pd.Series([doc.metadata["modality"] for doc in documents])
    print(modalities.value_counts())

    # remove old data, then upload the new documents
    try:
        index.delete(delete_all=True, namespace=PINECONE_NAMESPACE)
    except Exception as e:
        print("Namespace was empty:", e)

    vectorstore.add_documents(documents)
    print("Uploaded to Pinecone")

    return len(documents)
