


from src.retrieval.retrieval_service import retrieve_documents
from src.llm.gemini_service import generate_answer


def ask_question(
    question: str,
    top_k: int = 3,
) -> dict:

    retrieved_chunks = retrieve_documents(
        question=question,
        top_k=top_k,
    )

    if not retrieved_chunks:
        return {
            "answer": (
                "No relevant information was found "
                "in the stored sources."
            ),
            "sources": [],
        }

    context_parts = []

    for index, chunk in enumerate(
        retrieved_chunks,
        start=1,
    ):
        metadata = chunk["metadata"]

        source = metadata.get("source", "Unknown")
        source_type = metadata.get("source_type", "unknown")
        page = metadata.get("page", 0)
        title = metadata.get("title", source)

        context_parts.append(
            f"""
Source {index}
Type: {source_type}
Title: {title}
Source: {source}
Page: {page}

Content:
{chunk["content"]}
"""
        )

    context = "\n\n".join(context_parts)

    answer = generate_answer(
        question=question,
        context=context,
    )

    sources = []

    for chunk in retrieved_chunks:
        metadata = chunk["metadata"]

        sources.append({
            "source": metadata.get("source"),
            "source_type": metadata.get("source_type"),
            "title": metadata.get("title"),
            "page": metadata.get("page"),
            "content": chunk["content"],
            "distance": chunk["distance"],
        })

    return {
        "answer": answer,
        "sources": sources,
    }
