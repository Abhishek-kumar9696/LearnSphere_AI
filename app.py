import logging

import streamlit as st
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.ingestion.web_loader import crawl_website
from src.ingestion.pdf_loader import load_pdf
from src.vectorstore.chroma_service import get_vector_store
from src.llm.gemini_service import create_gemini_model
from src.rag.rag_pipeline import answer_question


# --------------------------------------------------
# Configuration
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="LearnSphere AI",
    page_icon="📚",
    layout="wide",
)

st.title("LearnSphere AI")
st.caption("Personalized RAG Learning Assistant")


# --------------------------------------------------
# Initialize services
# --------------------------------------------------

@st.cache_resource
def initialize_services():
    vector_store = get_vector_store()
    llm = create_gemini_model()

    return vector_store, llm


try:
    vector_store, llm = initialize_services()

except Exception:
    logger.exception(
        "Failed to initialize application services"
    )

    st.error(
        "Could not initialize the vector store or LLM. "
        "Check your configuration and API key."
    )

    st.stop()


# --------------------------------------------------
# Document chunking and indexing
# --------------------------------------------------

def split_documents(documents):
    """Split documents while preserving metadata."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
    )

    return splitter.split_documents(documents)


def index_documents(documents):
    """Chunk documents and store them in ChromaDB."""

    if not documents:
        raise ValueError(
            "No readable documents were loaded."
        )

    chunks = split_documents(documents)

    if not chunks:
        raise ValueError(
            "No chunks were generated."
        )

    vector_store.add_documents(chunks)

    return len(chunks)


# --------------------------------------------------
# Section 1: Upload and ingest knowledge
# --------------------------------------------------

st.header("Upload or Ingest Knowledge")

pdf_tab, website_tab = st.tabs(
    ["Upload PDF", "Website URL"]
)


# --------------------------------------------------
# PDF ingestion
# --------------------------------------------------

with pdf_tab:

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        key="pdf_uploader",
    )

    if st.button(
        "Upload and Index PDF",
        key="index_pdf",
        type="primary",
    ):

        if uploaded_file is None:
            st.warning(
                "Please select a PDF file."
            )

        else:
            with st.spinner(
                "Reading and indexing PDF..."
            ):

                try:
                    file_bytes = uploaded_file.getvalue()

                    documents = load_pdf(
                        file_bytes=file_bytes,
                        filename=uploaded_file.name,
                    )

                    chunk_count = index_documents(
                        documents
                    )

                    st.success(
                        f"PDF indexed successfully. "
                        f"{len(documents)} pages processed, "
                        f"{chunk_count} chunks stored."
                    )

                except Exception as error:
                    logger.exception(
                        "PDF ingestion failed"
                    )

                    st.error(
                        f"PDF processing failed: {error}"
                    )


# --------------------------------------------------
# Question-aware website crawling
# --------------------------------------------------

with website_tab:

    website_url = st.text_input(
        "Enter website URL",
        placeholder="https://www.geeksforgeeks.org/",
        key="website_url",
    )

    crawl_topic = st.text_input(
        "What do you want to learn from this website?",
        placeholder="C++ inheritance",
        key="crawl_topic",
    )

    col1, col2 = st.columns(2)

    with col1:
        max_pages = st.number_input(
            "Maximum pages",
            min_value=1,
            max_value=100,
            value=20,
            step=5,
        )

    with col2:
        max_depth = st.number_input(
            "Maximum crawl depth",
            min_value=0,
            max_value=5,
            value=2,
            step=1,
        )

    if st.button(
        "Crawl and Index Relevant Pages",
        key="index_website",
        type="primary",
    ):

        if not website_url.strip():
            st.warning(
                "Please enter a website URL."
            )

        elif not crawl_topic.strip():
            st.warning(
                "Please enter a learning topic."
            )

        else:
            with st.spinner(
                "Discovering relevant pages and indexing..."
            ):

                try:
                    # This function must be implemented
                    # in src/ingestion/web_loader.py.
                    documents = crawl_website(
                        url=website_url.strip(),
                        topic=crawl_topic.strip(),
                        max_pages=int(max_pages),
                        max_depth=int(max_depth),
                    )

                    if not documents:
                        st.warning(
                            "No relevant pages were found. "
                            "Try another topic or website."
                        )

                    else:
                        chunk_count = index_documents(
                            documents
                        )

                        st.success(
                            f"Website indexing completed. "
                            f"{len(documents)} pages processed, "
                            f"{chunk_count} chunks stored."
                        )

                        st.subheader(
                            "Indexed webpages"
                        )

                        for document in documents:
                            title = document.metadata.get(
                                "title",
                                document.metadata.get(
                                    "source",
                                    "Unknown page",
                                ),
                            )

                            source = document.metadata.get(
                                "source",
                                "",
                            )

                            st.markdown(
                                f"- [{title}]({source})"
                                if source.startswith(
                                    ("http://", "https://")
                                )
                                else f"- {title}"
                            )

                except Exception as error:
                    logger.exception(
                        "Website ingestion failed"
                    )

                    st.error(
                        f"Website processing failed: {error}"
                    )


# --------------------------------------------------
# Section 2: Ask questions
# --------------------------------------------------

st.divider()
st.header("Ask Questions")


def get_available_sources():
    """Get indexed source URLs from ChromaDB."""

    collection_data = vector_store.get(
        include=["metadatas"]
    )

    metadatas = (
        collection_data.get("metadatas") or []
    )

    return sorted(
        {
            metadata.get("source")
            for metadata in metadatas
            if metadata
            and metadata.get("source")
        }
    )


try:
    available_sources = get_available_sources()

except Exception:
    logger.exception(
        "Failed to retrieve indexed sources"
    )

    available_sources = []


if not available_sources:
    st.info(
        "No documents have been indexed yet. "
        "Upload a PDF or crawl a website first."
    )


selected_sources = st.multiselect(
    "Select knowledge sources",
    options=available_sources,
    default=available_sources,
    help="Select the sources you want to search.",
)


question = st.text_input(
    "Ask a question",
    placeholder="What would you like to learn?",
    key="question_input",
)


if st.button(
    "Ask LearnSphere AI",
    key="ask_question",
    type="primary",
):

    if not question.strip():
        st.warning(
            "Please enter a question."
        )

    elif not available_sources:
        st.warning(
            "Please index a PDF or website first."
        )

    else:
        with st.spinner(
            "Retrieving context and generating answer..."
        ):

            try:
                result = answer_question(
                    question=question.strip(),
                    vector_store=vector_store,
                    llm=llm,
                    selected_sources=(
                        selected_sources or None
                    ),
                    k=5,
                )

                st.subheader("Answer")
                st.markdown(result["answer"])

                st.subheader("Sources")

                sources = result.get(
                    "sources",
                    [],
                )

                if not sources:
                    st.write(
                        "No source references were returned."
                    )

                for source in sources:

                    source_name = source.get(
                        "title"
                    ) or source.get(
                        "source",
                        "Unknown source",
                    )

                    page = source.get("page")

                    if page is not None:
                        source_name += (
                            f" — Page {page}"
                        )

                    with st.expander(source_name):

                        st.write(
                            source.get(
                                "preview",
                                "",
                            )
                        )

                        source_url = source.get(
                            "source",
                            "",
                        )

                        if source_url.startswith(
                            ("http://", "https://")
                        ):
                            st.markdown(
                                f"[Open source webpage]({source_url})"
                            )

            except Exception:
                logger.exception(
                    "Question answering failed"
                )

                st.error(
                    "Unable to generate an answer. "
                    "Check the application logs."
                )
