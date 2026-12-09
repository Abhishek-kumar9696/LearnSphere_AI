

# from src.embeddings.embedding_service import embed_query
# from src.vectorstore.vector_repository import get_collection


# def retrieve_documents(
#     question: str,
#     top_k: int = 3,
# ) -> list[dict]:

#     question = question.strip()

#     if not question:
#         raise ValueError("Question cannot be empty.")

#     if top_k < 1:
#         raise ValueError("top_k must be at least 1.")

#     collection = get_collection()
#     total_records = collection.count()

#     if total_records == 0:
#         return []

#     query_vector = embed_query(question)

#     results = collection.query(
#         query_embeddings=[query_vector],
#         n_results=min(top_k, total_records),
#         include=[
#             "documents",
#             "metadatas",
#             "distances",
#         ],
#     )

#     documents = results.get("documents", [[]])[0]
#     metadatas = results.get("metadatas", [[]])[0]
#     distances = results.get("distances", [[]])[0]
#     ids = results.get("ids", [[]])[0]

#     retrieved = []

#     for index, content in enumerate(documents):
#         retrieved.append({
#             "id": ids[index],
#             "content": content,
#             "metadata": metadatas[index],
#             "distance": distances[index],
#         })

#     return retrieved





from __future__ import annotations

from typing import Any, Sequence

from langchain_core.documents import Document


def build_source_filter(
    selected_sources: Sequence[str] | None,
) -> dict[str, Any] | None:
    """
    Build a Chroma metadata filter for selected document sources.

    Documents must contain metadata["source"].
    """
    if not selected_sources:
        return None

    sources = [
        source.strip()
        for source in selected_sources
        if source and source.strip()
    ]

    if not sources:
        return None

    if len(sources) == 1:
        return {"source": sources[0]}

    return {"source": {"$in": sources}}


def retrieve_documents(
    vector_store,
    question: str,
    *,
    selected_sources: Sequence[str] | None = None,
    k: int = 5,
    fetch_k: int = 15,
    lambda_mult: float = 0.65,
) -> list[Document]:
    """
    Retrieve relevant and diverse chunks using Chroma MMR.

    Args:
        vector_store: Existing LangChain Chroma vector store.
        question: User's question.
        selected_sources: Optional source URLs or document names.
        k: Number of final chunks.
        fetch_k: Number of candidates considered by MMR.
        lambda_mult: 0 = diversity-focused, 1 = relevance-focused.
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if k < 1:
        raise ValueError("k must be greater than zero.")

    if fetch_k < k:
        fetch_k = k

    metadata_filter = build_source_filter(selected_sources)

    search_kwargs: dict[str, Any] = {
        "k": k,
        "fetch_k": fetch_k,
        "lambda_mult": lambda_mult,
    }

    if metadata_filter:
        search_kwargs["filter"] = metadata_filter

    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs=search_kwargs,
    )

    documents = retriever.invoke(question)

    return deduplicate_documents(documents)


def deduplicate_documents(
    documents: list[Document],
) -> list[Document]:
    """
    Remove duplicate chunks while preserving retrieval order.
    """
    seen: set[str] = set()
    unique_documents: list[Document] = []

    for document in documents:
        normalized_content = " ".join(
            document.page_content.split()
        ).casefold()

        if not normalized_content:
            continue

        if normalized_content in seen:
            continue

        seen.add(normalized_content)
        unique_documents.append(document)

    return unique_documents


def build_context(
    documents: list[Document],
    max_chars: int = 18000,
) -> str:
    """
    Build a bounded context string from retrieved documents.
    """
    context_parts: list[str] = []
    total_chars = 0

    for index, document in enumerate(documents, start=1):
        content = document.page_content.strip()

        if not content:
            continue

        remaining = max_chars - total_chars

        if remaining <= 0:
            break

        content = content[:remaining]

        source = document.metadata.get(
            "source",
            "Unknown source",
        )

        page = document.metadata.get("page")

        source_label = str(source)

        if page is not None:
            source_label += f" | Page: {page}"

        part = (
            f"[Source {index}: {source_label}]\n"
            f"{content}"
        )

        context_parts.append(part)
        total_chars += len(content)

    return "\n\n---\n\n".join(context_parts)
