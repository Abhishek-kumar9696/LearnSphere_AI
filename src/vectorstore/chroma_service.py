
from langchain_chroma import Chroma

from src.config.settings import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIRECTORY,
)

from src.embeddings.embedding_service import (
    create_embedding_model,
)


def get_vector_store() -> Chroma:
    """
    Return the persistent Chroma vector store.
    """

    embeddings = create_embedding_model()

    return Chroma(
        collection_name=CHROMA_COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_PERSIST_DIRECTORY,
    )
