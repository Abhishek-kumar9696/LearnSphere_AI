


# from src.retrieval.retrieval_service import retrieve_documents
# from src.llm.gemini_service import generate_answer


# def ask_question(
#     question: str,
#     top_k: int = 3,
# ) -> dict:

#     retrieved_chunks = retrieve_documents(
#         question=question,
#         top_k=top_k,
#     )

#     if not retrieved_chunks:
#         return {
#             "answer": (
#                 "No relevant information was found "
#                 "in the stored sources."
#             ),
#             "sources": [],
#         }

#     context_parts = []

#     for index, chunk in enumerate(
#         retrieved_chunks,
#         start=1,
#     ):
#         metadata = chunk["metadata"]

#         source = metadata.get("source", "Unknown")
#         source_type = metadata.get("source_type", "unknown")
#         page = metadata.get("page", 0)
#         title = metadata.get("title", source)

#         context_parts.append(
#             f"""
# Source {index}
# Type: {source_type}
# Title: {title}
# Source: {source}
# Page: {page}

# Content:
# {chunk["content"]}
# """
#         )

#     context = "\n\n".join(context_parts)

#     answer = generate_answer(
#         question=question,
#         context=context,
#     )

#     sources = []

#     for chunk in retrieved_chunks:
#         metadata = chunk["metadata"]

#         sources.append({
#             "source": metadata.get("source"),
#             "source_type": metadata.get("source_type"),
#             "title": metadata.get("title"),
#             "page": metadata.get("page"),
#             "content": chunk["content"],
#             "distance": chunk["distance"],
#         })

#     return {
#         "answer": answer,
#         "sources": sources,
#     }




# from __future__ import annotations

# from typing import Sequence

# from langchain_core.documents import Document

# from src.retrieval.retrieval_service import (
#     retrieve_documents,
#     build_context,
# )


# def format_sources(
#     documents: list[Document],
# ) -> list[dict]:
#     """
#     Convert retrieved document metadata into UI-friendly sources.
#     """
#     sources: list[dict] = []
#     seen: set[tuple[str, str | None]] = set()

#     for document in documents:
#         metadata = document.metadata

#         source = str(
#             metadata.get("source", "Unknown source")
#         )

#         page = metadata.get("page")
#         page_value = str(page) if page is not None else None

#         key = (source, page_value)

#         if key in seen:
#             continue

#         seen.add(key)

#         sources.append(
#             {
#                 "source": source,
#                 "page": page_value,
#                 "preview": document.page_content[:300],
#             }
#         )

#     return sources


# def answer_question(
#     question: str,
#     vector_store,
#     llm,
#     *,
#     selected_sources: Sequence[str] | None = None,
#     k: int = 5,
# ) -> dict:
#     """
#     Retrieve relevant context and generate a grounded answer.

#     Returns:
#         {
#             "answer": str,
#             "sources": list[dict],
#             "retrieved_documents": list[Document]
#         }
#     """
#     documents = retrieve_documents(
#         vector_store,
#         question,
#         selected_sources=selected_sources,
#         k=k,
#         fetch_k=max(k * 3, 15),
#         lambda_mult=0.65,
#     )

#     if not documents:
#         return {
#             "answer": (
#                 "I couldn't find relevant information in "
#                 "the selected knowledge sources."
#             ),
#             "sources": [],
#             "retrieved_documents": [],
#         }

#     context = build_context(
#         documents,
#         max_chars=18000,
#     )

#     prompt = f"""
# You are LearnSphere AI, a knowledge-based learning assistant.

# Answer the user's question using only the provided context.

# Rules:
# - Do not invent facts that are not in the context.
# - If the context does not contain the answer, say so.
# - Explain technical concepts clearly.
# - When useful, organize the answer into steps or bullet points.
# - Mention source labels such as [Source 1] when supporting claims.

# CONTEXT:
# {context}

# QUESTION:
# {question}

# ANSWER:
# """

#     response = llm.invoke(prompt)

#     answer = (
#         response.content
#         if hasattr(response, "content")
#         else str(response)
#     )

#     return {
#         "answer": answer,
#         "sources": format_sources(documents),
#         "retrieved_documents": documents,
#     }



from __future__ import annotations

import logging
from typing import Sequence

from langchain_core.documents import Document

from src.retrieval.retrieval_service import (
    retrieve_documents,
    build_context,
)

logger = logging.getLogger(__name__)


def extract_answer_text(response) -> str:
    """
    Extract plain text from a LangChain/Gemini response.

    Handles:
    - AIMessage with string content
    - AIMessage with list of text content blocks
    - Plain string responses
    """
    content = getattr(response, "content", response)

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        text_parts = []

        for block in content:
            if isinstance(block, str):
                text_parts.append(block)

            elif isinstance(block, dict):
                if block.get("type") == "text":
                    text = block.get("text", "")

                    if isinstance(text, str):
                        text_parts.append(text)

        return "\n".join(text_parts).strip()

    return str(content).strip()


def format_sources(
    documents: list[Document],
) -> list[dict]:
    """
    Convert retrieved document metadata into UI-friendly sources.
    """
    sources: list[dict] = []
    seen: set[tuple[str, str | None]] = set()

    for document in documents:
        metadata = document.metadata

        source = str(
            metadata.get("source", "Unknown source")
        )

        page = metadata.get("page")
        page_value = (
            str(page)
            if page is not None
            else None
        )

        key = (source, page_value)

        if key in seen:
            continue

        seen.add(key)

        sources.append(
            {
                "source": source,
                "source_type": metadata.get(
                    "source_type",
                    "unknown",
                ),
                "title": metadata.get(
                    "title",
                    source,
                ),
                "page": page_value,
                "preview": document.page_content[:300],
            }
        )

    return sources


def answer_question(
    question: str,
    vector_store,
    llm,
    *,
    selected_sources: Sequence[str] | None = None,
    k: int = 5,
) -> dict:
    """
    Retrieve relevant context and generate a grounded answer.

    Returns:
        {
            "answer": str,
            "sources": list[dict],
            "retrieved_documents": list[Document]
        }
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    documents = retrieve_documents(
        vector_store,
        question.strip(),
        selected_sources=selected_sources,
        k=k,
        fetch_k=max(k * 3, 15),
        lambda_mult=0.65,
    )

    if not documents:
        return {
            "answer": (
                "I couldn't find relevant information in "
                "the selected knowledge sources."
            ),
            "sources": [],
            "retrieved_documents": [],
        }

    context = build_context(
        documents,
        max_chars=18000,
    )

    prompt = f"""
You are LearnSphere AI, a knowledge-based learning assistant.

Answer the user's question using only the provided context.

Instructions:
- Use only information supported by the context.
- Do not invent facts.
- If the context does not answer the question, say so.
- Explain technical concepts clearly.
- Use headings or bullet points when useful.
- Cite supporting context using labels such as [Source 1].
- Return the answer as normal readable text or Markdown.
- Do not return Python objects, metadata, or response signatures.

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
"""

    try:
        response = llm.invoke(prompt)
        answer = extract_answer_text(response)

    except Exception:
        logger.exception(
            "Failed to generate answer using LLM"
        )
        raise

    if not answer:
        answer = (
            "The model returned an empty response. "
            "Please try asking the question again."
        )

    return {
        "answer": answer,
        "sources": format_sources(documents),
        "retrieved_documents": documents,
    }
