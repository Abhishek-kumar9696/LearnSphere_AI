

from langchain_core.documents import Document

from src.ingestion.pdf_loader import load_pdf
from src.ingestion.web_loader import load_website
from src.ingestion.chunker import split_documents
from src.embeddings.embedding_service import embed_documents
from src.vectorstore.vector_repository import store_chunks


def ingest_pdf(file_bytes: bytes, filename: str) -> dict:
    documents = load_pdf(
        file_bytes=file_bytes,
        filename=filename,
    )

    return _process_documents(documents)


def ingest_website(url: str) -> dict:
    document = load_website(url)

    return _process_documents([document])


def _process_documents(
    documents: list[Document],
) -> dict:

    if not documents:
        raise ValueError("No documents were loaded.")

    chunks = split_documents(
        documents,
        chunk_size=800,
        chunk_overlap=150,
    )

    if not chunks:
        raise ValueError("No chunks were generated.")

    vectors = embed_documents(chunks)

    total_records = store_chunks(
        chunks=chunks,
        vectors=vectors,
    )

    return {
        "documents": len(documents),
        "chunks": len(chunks),
        "total_records": total_records,
    }
