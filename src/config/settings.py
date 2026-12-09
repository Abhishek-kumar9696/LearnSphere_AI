
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

CHAT_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.8-flash-lite",
)

EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001",
)

CHROMA_PERSIST_DIRECTORY = os.getenv(
    "CHROMA_PERSIST_DIRECTORY",
    str(BASE_DIR / "data" / "chroma_db"),
)

CHROMA_COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "personalised_rag",
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

MAX_CRAWL_PAGES = int(
    os.getenv("MAX_CRAWL_PAGES", "30")
)

MAX_CRAWL_DEPTH = int(
    os.getenv("MAX_CRAWL_DEPTH", "3")
)


def validate_settings() -> None:
    """
    Validate required application configuration.
    """

    if not GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is missing. "
            "Add it to your .env file."
        )

    if CHUNK_SIZE <= 0:
        raise ValueError("CHUNK_SIZE must be positive.")

    if CHUNK_OVERLAP < 0:
        raise ValueError(
            "CHUNK_OVERLAP cannot be negative."
        )

    if CHUNK_OVERLAP >= CHUNK_SIZE:
        raise ValueError(
            "CHUNK_OVERLAP must be smaller than CHUNK_SIZE."
        )

    if MAX_CRAWL_PAGES <= 0:
        raise ValueError(
            "MAX_CRAWL_PAGES must be positive."
        )

    if MAX_CRAWL_DEPTH < 0:
        raise ValueError(
            "MAX_CRAWL_DEPTH cannot be negative."
        )
