import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"

st.title("Multimodal Document Assistant")
st.write("Upload a PDF, then ask questions about its text, tables and charts.")

pdf = st.file_uploader("Upload a PDF", type="pdf")

if pdf and st.button("Index"):
    with st.spinner("Indexing document..."):
        try:
            r = requests.post(
                f"{API_BASE}/upload",
                files={"file": (pdf.name, pdf.getvalue(), "application/pdf")},
                timeout=600,
            )
            r.raise_for_status()
            st.success(f"Indexed {pdf.name}")
        except Exception as e:
            st.error(f"Upload failed: {e}")

question = st.text_input("Your question")

if st.button("Ask"):
    if not question.strip():
        st.warning("Please type a question first.")
    else:
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    f"{API_BASE}/ask", json={"question": question}, timeout=120
                )
                response.raise_for_status()
                data = response.json()
            except Exception as e:
                st.error(f"Could not get an answer: {e}")
                st.stop()

        st.subheader("Answer")
        st.write(data["answer"])

        # st.subheader("Sources")
        # for s in data["sources"]:
        #     st.write(f"Page {s['page']} | {s['modality']}")

        if data["image_paths"]:
            st.subheader("Retrieved charts")
            for path in data["image_paths"]:
                st.image(path)