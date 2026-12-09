

import hashlib
from pathlib import Path

import chromadb
from langchain_core.documents import Document


PERSIST_DIRECTORY = Path("data/chroma_db")
COLLECTION_NAME = "learning_documents"


def get_collection():
    PERSIST_DIRECTORY.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(PERSIST_DIRECTORY)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
    )


def store_chunks(
    chunks: list[Document],
    vectors: list[list[float]],
) -> int:

    if len(chunks) != len(vectors):
        raise ValueError("Chunks and vectors must have equal length.")

    if not chunks:
        return 0

    collection = get_collection()

    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:
        metadata = chunk.metadata

        source = str(metadata.get("source", "unknown"))
        source_type = str(metadata.get("source_type", "pdf"))
        page = int(metadata.get("page", 0))
        chunk_index = int(metadata.get("chunk_index", 0))

        unique_value = (
            f"{source_type}:{source}:{page}:"
            f"{chunk_index}:{chunk.page_content}"
        )

        chunk_id = hashlib.sha256(
            unique_value.encode("utf-8")
        ).hexdigest()

        ids.append(chunk_id)
        documents.append(chunk.page_content)

        stored_metadata = {
            "source": source,
            "source_type": source_type,
            "page": page,
            "chunk_index": chunk_index,
        }

        title = metadata.get("title")

        if title:
            stored_metadata["title"] = str(title)

        metadatas.append(stored_metadata)

    collection.upsert(
        ids=ids,
        embeddings=vectors,
        documents=documents,
        metadatas=metadatas,
    )

    return collection.count()


def get_source_list() -> list[dict]:
    collection = get_collection()

    records = collection.get(
        include=["metadatas"],
    )

    unique_sources = {}

    for metadata in records.get("metadatas", []):
        source = metadata.get("source")

        if source:
            unique_sources[source] = {
                "source": source,
                "source_type": metadata.get("source_type", "pdf"),
                "title": metadata.get("title", source),
            }

    return list(unique_sources.values())


def inspect_stored_data(limit: int = 3):
    collection = get_collection()

    return collection.get(
        limit=limit,
        include=["documents", "metadatas"],
    )
