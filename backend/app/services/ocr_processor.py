"""
rag_pymupdf_ocr_chroma.py

Uses PDF as KB to answer questions

RAG pipeline for PDFs with text + images using:
- PyMuPDF for text + image extraction
- pytesseract OCR
- LangChain for chunking, embeddings, Chroma vectorstore, and QA chain
"""

import io
import os
from typing import List, Optional

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from langchain.embeddings import OpenAIEmbeddings, HuggingFaceEmbeddings
from langchain.vectorstores import Chroma
from langchain.chat_models import ChatOpenAI
from langchain.chains import RetrievalQA


# ---------- Loader: PyMuPDF + OCR ----------
class OCRPyMuPDFLoader:
    def __init__(self, file_path: str, ocr: bool = True, tesseract_lang: str = "eng"):
        self.file_path = file_path
        self.ocr = ocr
        self.tesseract_lang = tesseract_lang

    def load(self) -> List[Document]:
        docs: List[Document] = []
        pdf_doc = fitz.open(self.file_path)

        for page_num, page in enumerate(pdf_doc, start=1):
            text = page.get_text("text") or ""
            text = text.strip()

            ocr_text_parts = []
            if self.ocr:
                for img_index, img in enumerate(page.get_images(full=True)):
                    xref = img[0]
                    base_image = pdf_doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                    ocr_result = pytesseract.image_to_string(
                        image, lang=self.tesseract_lang
                    )
                    if ocr_result.strip():
                        ocr_text_parts.append(
                            f"[OCR image {img_index + 1}]\n{ocr_result.strip()}"
                        )

            full_text = text
            if ocr_text_parts:
                full_text = (full_text + "\n\n" if full_text else "") + "\n\n".join(
                    ocr_text_parts
                )

            metadata = {
                "source": os.path.abspath(self.file_path),
                "page": page_num,
                "has_text": bool(text),
                "has_images_with_ocr": bool(ocr_text_parts),
            }

            docs.append(
                Document(page_content=full_text if full_text else "", metadata=metadata)
            )
        return docs


# ---------- Utility: load multiple PDFs ----------
def load_pdfs(
    paths: List[str], ocr: bool = True, tesseract_lang: str = "eng"
) -> List[Document]:
    all_docs: List[Document] = []
    for p in paths:
        loader = OCRPyMuPDFLoader(p, ocr=ocr, tesseract_lang=tesseract_lang)
        docs = loader.load()
        docs = [d for d in docs if d.page_content.strip()]
        all_docs.extend(docs)
    return all_docs


# ---------- Text splitting ----------
def chunk_documents(
    documents: List[Document], chunk_size: int = 500, chunk_overlap: int = 50
) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    split_docs: List[Document] = []
    for d in documents:
        pieces = splitter.split_text(d.page_content)
        for i, p in enumerate(pieces):
            meta = dict(d.metadata)
            meta.update({"chunk": i})
            split_docs.append(Document(page_content=p, metadata=meta))
    return split_docs


# ---------- Embeddings ----------
def get_embeddings(backend: str = "auto"):
    if backend == "openai" or (backend == "auto" and os.getenv("OPENAI_API_KEY")):
        print("Using OpenAI embeddings.")
        return OpenAIEmbeddings()
    else:
        print("Using HuggingFace embeddings (all-MiniLM-L6-v2).")
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


# ---------- Chroma vectorstore ----------
def create_vectorstore(
    documents: List[Document],
    persist_path: Optional[str] = None,
    embeddings_backend: str = "auto",
) -> Chroma:
    embeddings = get_embeddings(embeddings_backend)
    print(f"Creating Chroma vectorstore from {len(documents)} chunks...")

    if persist_path:
        os.makedirs(persist_path, exist_ok=True)
        vectorstore = Chroma.from_documents(
            documents=documents, embedding=embeddings, persist_directory=persist_path
        )
        vectorstore.persist()
        print(f"Saved Chroma index to: {persist_path}")
    else:
        vectorstore = Chroma.from_documents(documents=documents, embedding=embeddings)
    return vectorstore


def load_vectorstore(persist_path: str, embeddings_backend: str = "auto") -> Chroma:
    embeddings = get_embeddings(embeddings_backend)
    return Chroma(persist_directory=persist_path, embedding=embeddings)


# ---------- QA chain ----------
def build_qa_chain(vectorstore: Chroma, llm_temperature: float = 0.0):
    if os.getenv("OPENAI_API_KEY"):
        llm = ChatOpenAI(temperature=llm_temperature, model_name="gpt-4o-mini")
    else:
        raise RuntimeError(
            "No OPENAI_API_KEY found. Replace with a local LLM if needed."
        )

    retriever = vectorstore.as_retriever(
        search_type="similarity", search_kwargs={"k": 4}
    )
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm, chain_type="stuff", retriever=retriever, return_source_documents=True
    )
    return qa_chain


# ---------- Full pipeline ----------
def build_and_persist_index(
    pdf_paths: List[str],
    persist_dir: Optional[str] = "./chroma_index",
    use_ocr: bool = True,
):
    print("Loading PDFs with OCR ...")
    docs = load_pdfs(pdf_paths, ocr=use_ocr)
    print(f"Loaded {len(docs)} pages.")
    print("Chunking documents ...")
    chunks = chunk_documents(docs, chunk_size=500, chunk_overlap=50)
    print(f"Total chunks: {len(chunks)}")
    vs = create_vectorstore(chunks, persist_path=persist_dir)
    return vs


def answer_query_with_index(
    query: str, persist_dir: str = "./chroma_index", embeddings_backend: str = "auto"
):
    vs = load_vectorstore(persist_dir, embeddings_backend)
    qa = build_qa_chain(vs)
    print("Running query ...")
    result = qa(query)
    answer = result["result"]
    sources = result.get("source_documents", [])
    return answer, sources


# ---------- Example usage ----------
if __name__ == "__main__":
    pdf_files = ["example.pdf"]  # replace with your PDFs
    persist_dir = "./chroma_index"
    use_ocr = True

    # 1) Build index
    vs = build_and_persist_index(pdf_files, persist_dir=persist_dir, use_ocr=use_ocr)

    # 2) Query
    q = "Summarize the documents. What are the key points on page 2?"
    if os.getenv("OPENAI_API_KEY"):
        try:
            answer, sources = answer_query_with_index(q, persist_dir=persist_dir)
            print("=== ANSWER ===")
            print(answer)
            print("\n=== SOURCES ===")
            for s in sources:
                print(s.metadata)
        except Exception as e:
            print("Error running QA chain:", e)
    else:
        print("OpenAI key not set. Set OPENAI_API_KEY or swap LLM for a local model.")


"""
    Use below code to fetch answers
"""

# from rag_pymupdf_ocr_chroma import answer_query_with_index

# query = "Summarize the key points on page 2"

# answer, sources = answer_query_with_index(query, persist_dir="./chroma_index")

# print("=== ANSWER ===")
# print(answer)

# print("\n=== SOURCES ===")
# for s in sources:
#     print(s.metadata)
