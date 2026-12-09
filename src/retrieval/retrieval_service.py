

from src.embeddings.embedding_service import embed_query
from src.vectorstore.vector_repository import get_collection


def retrieve_documents(
    question: str,
    top_k: int = 3,
) -> list[dict]:

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    collection = get_collection()
    total_records = collection.count()

    if total_records == 0:
        return []

    query_vector = embed_query(question)

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(top_k, total_records),
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    ids = results.get("ids", [[]])[0]

    retrieved = []

    for index, content in enumerate(documents):
        retrieved.append({
            "id": ids[index],
            "content": content,
            "metadata": metadatas[index],
            "distance": distances[index],
        })

    return retrieved
