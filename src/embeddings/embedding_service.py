

import os

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document


def create_embedding_model():
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing.")

    model_name = os.getenv(
        "EMBEDDING_MODEL",
        "gemini-embedding-2-preview",
    )

    return GoogleGenerativeAIEmbeddings(
        model=model_name,
        google_api_key=api_key,
    )


def embed_documents(
    chunks: list[Document],
) -> list[list[float]]:

    if not chunks:
        return []

    model = create_embedding_model()

    texts = [chunk.page_content for chunk in chunks]

    vectors = model.embed_documents(texts)

    if len(vectors) != len(chunks):
        raise RuntimeError("Embedding count mismatch.")

    return vectors


def embed_query(question: str) -> list[float]:
    if not question.strip():
        raise ValueError("Question cannot be empty.")

    model = create_embedding_model()

    return model.embed_query(question)
