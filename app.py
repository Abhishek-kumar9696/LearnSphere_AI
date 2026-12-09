
# # import hashlib

# # import streamlit as st
# # from dotenv import load_dotenv

# # from src.ingestion.ingestion_service import (
# #     ingest_pdf,
# #     ingest_website,
# # )
# # from src.rag.rag_pipeline import ask_question
# # from src.vectorstore.vector_repository import get_source_list


# # load_dotenv()

# # st.set_page_config(
# #     page_title="Personalized RAG Learning Assistant",
# #     page_icon="📚",
# #     layout="wide",
# # )

# # st.title("Personalized RAG Learning Assistant")
# # st.caption("Level 2 — PDF + Website RAG")


# # # --------------------------------------------------
# # # Session state
# # # --------------------------------------------------

# # if "last_ingestion" not in st.session_state:
# #     st.session_state.last_ingestion = None

# # if "last_answer" not in st.session_state:
# #     st.session_state.last_answer = None


# # # --------------------------------------------------
# # # Source ingestion
# # # --------------------------------------------------

# # st.header("Add Knowledge Sources")

# # pdf_tab, website_tab = st.tabs([
# #     "Upload PDF",
# #     "Add Website",
# # ])


# # # ---------------- PDF ----------------

# # with pdf_tab:
# #     uploaded_file = st.file_uploader(
# #         "Choose a PDF document",
# #         type=["pdf"],
# #     )

# #     if uploaded_file is not None:
# #         file_bytes = uploaded_file.getvalue()

# #         file_hash = hashlib.sha256(
# #             file_bytes
# #         ).hexdigest()

# #         st.caption(
# #             f"Selected file: {uploaded_file.name}"
# #         )

# #         if uploaded_file.size > 20 * 1024 * 1024:
# #             st.error("PDF must be smaller than 20 MB.")

# #         elif st.button(
# #             "Process PDF",
# #             type="primary",
# #             key="process_pdf",
# #         ):
# #             try:
# #                 with st.spinner(
# #                     "Extracting, chunking and embedding PDF..."
# #                 ):
# #                     result = ingest_pdf(
# #                         file_bytes=file_bytes,
# #                         filename=uploaded_file.name,
# #                     )

# #                 st.session_state.last_ingestion = {
# #                     "source": uploaded_file.name,
# #                     "source_type": "pdf",
# #                     "file_hash": file_hash,
# #                     "result": result,
# #                 }

# #                 st.success("PDF processed successfully.")

# #             except Exception as error:
# #                 st.error("PDF processing failed.")

# #                 with st.expander("Technical details"):
# #                     st.exception(error)


# # # ---------------- Website ----------------

# # with website_tab:
# #     with st.form("website_form"):
# #         website_url = st.text_input(
# #             "Website URL",
# #             placeholder="https://example.com/article",
# #         )

# #         submitted = st.form_submit_button(
# #             "Process Website",
# #             type="primary",
# #         )

# #     if submitted:
# #         if not website_url.strip():
# #             st.warning("Enter a website URL.")

# #         else:
# #             try:
# #                 with st.spinner(
# #                     "Fetching, chunking and embedding website..."
# #                 ):
# #                     result = ingest_website(
# #                         website_url
# #                     )

# #                 st.session_state.last_ingestion = {
# #                     "source": website_url,
# #                     "source_type": "website",
# #                     "result": result,
# #                 }

# #                 st.success("Website processed successfully.")

# #             except Exception as error:
# #                 st.error("Website processing failed.")

# #                 with st.expander("Technical details"):
# #                     st.exception(error)


# # # --------------------------------------------------
# # # Ingestion result
# # # --------------------------------------------------

# # if st.session_state.last_ingestion:
# #     ingestion = st.session_state.last_ingestion
# #     result = ingestion["result"]

# #     st.subheader("Last Ingestion Result")

# #     col1, col2, col3 = st.columns(3)

# #     col1.metric(
# #         "Documents",
# #         result["documents"],
# #     )

# #     col2.metric(
# #         "Chunks created",
# #         result["chunks"],
# #     )

# #     col3.metric(
# #         "Total stored chunks",
# #         result["total_records"],
# #     )

# #     st.caption(
# #         f"Source: {ingestion['source']}"
# #     )


# # # --------------------------------------------------
# # # Stored sources
# # # --------------------------------------------------

# # st.divider()
# # st.header("Stored Knowledge Sources")

# # try:
# #     sources = get_source_list()

# #     if sources:
# #         for source in sources:
# #             source_type = source["source_type"]
# #             title = source["title"]
# #             location = source["source"]

# #             st.write(
# #                 f"**{title}** — {source_type}"
# #             )
# #             st.caption(location)

# #     else:
# #         st.info("No sources have been processed yet.")

# # except Exception as error:
# #     st.error("Unable to load source list.")

# #     with st.expander("Technical details"):
# #         st.exception(error)


# # # --------------------------------------------------
# # # Question answering
# # # --------------------------------------------------

# # st.divider()
# # st.header("Ask Questions")

# # with st.form("question_form"):
# #     question = st.text_input(
# #         "Your question",
# #         placeholder="Explain the main concept...",
# #     )

# #     top_k = st.slider(
# #         "Number of chunks to retrieve",
# #         min_value=1,
# #         max_value=5,
# #         value=3,
# #     )

# #     ask_submitted = st.form_submit_button(
# #         "Generate Answer",
# #         type="primary",
# #     )


# # if ask_submitted:
# #     if not question.strip():
# #         st.warning("Enter a question.")

# #     else:
# #         try:
# #             with st.spinner(
# #                 "Retrieving context and generating answer..."
# #             ):
# #                 result = ask_question(
# #                     question=question,
# #                     top_k=top_k,
# #                 )

# #             st.session_state.last_answer = result

# #         except Exception as error:
# #             st.error("Unable to generate answer.")

# #             with st.expander("Technical details"):
# #                 st.exception(error)


# # # --------------------------------------------------
# # # Display answer and citations
# # # --------------------------------------------------

# # if st.session_state.last_answer:
# #     result = st.session_state.last_answer

# #     st.subheader("Answer")
# #     st.markdown(result["answer"])

# #     st.subheader("Retrieved Sources")

# #     if result["sources"]:
# #         for index, source in enumerate(
# #             result["sources"],
# #             start=1,
# #         ):
# #             title = source.get("title") or source["source"]
# #             source_type = source.get("source_type", "unknown")

# #             with st.expander(
# #                 f"Source {index}: {title}"
# #             ):
# #                 st.write("Type:", source_type)
# #                 st.write("Source:", source["source"])

# #                 if source_type == "pdf":
# #                     st.write("Page:", source["page"])

# #                 st.markdown("**Retrieved text:**")
# #                 st.write(source["content"])

# #                 st.caption(
# #                     f"Vector distance: "
# #                     f"{source['distance']:.4f}"
# #                 )

# #     else:
# #         st.info("No supporting source chunks were retrieved.")












# import tempfile
# from pathlib import Path

# import streamlit as st

# from src.config.settings import (
#     MAX_CRAWL_DEPTH,
#     MAX_CRAWL_PAGES,
#     validate_settings,
# )

# from src.ingestion.ingestion_service import (
#     ingest_website,
#     ingest_pdf,
# )

# from src.rag.rag_pipeline import (
#     answer_question,
# )


# st.set_page_config(
#     page_title="Personalized RAG Learning Assistant",
#     page_icon="📚",
#     layout="wide",
# )


# # --------------------------------------------------
# # Configuration
# # --------------------------------------------------

# try:
#     validate_settings()
# except ValueError as error:
#     st.error(str(error))
#     st.stop()


# # --------------------------------------------------
# # Header
# # --------------------------------------------------

# st.title("Personalized RAG Learning Assistant")

# st.write(
#     """
#     Learn from your selected websites and PDF documents.
#     Add your sources, index their content, and ask
#     questions based on the information you provide.
#     """
# )


# # --------------------------------------------------
# # Website ingestion
# # --------------------------------------------------

# st.header("1. Add a Website")

# website_url = st.text_input(
#     "Website URL",
#     placeholder="https://example.com",
# )

# col1, col2 = st.columns(2)

# with col1:
#     max_pages = st.number_input(
#         "Maximum pages",
#         min_value=1,
#         max_value=200,
#         value=MAX_CRAWL_PAGES,
#     )

# with col2:
#     max_depth = st.number_input(
#         "Maximum crawl depth",
#         min_value=0,
#         max_value=10,
#         value=MAX_CRAWL_DEPTH,
#     )


# if st.button(
#     "Crawl and Index Website",
#     type="primary",
# ):
#     if not website_url.strip():
#         st.warning(
#             "Please enter a website URL."
#         )
#     else:
#         try:
#             with st.spinner(
#                 "Crawling website and indexing content..."
#             ):
#                 chunk_count = ingest_website(
#                     url=website_url.strip(),
#                     max_pages=int(max_pages),
#                     max_depth=int(max_depth),
#                 )

#             st.success(
#                 f"Website indexed successfully. "
#                 f"Stored {chunk_count} chunks."
#             )

#         except Exception as error:
#             st.error(
#                 f"Website ingestion failed: {error}"
#             )


# # --------------------------------------------------
# # PDF ingestion
# # --------------------------------------------------

# st.divider()

# st.header("2. Upload a PDF")

# uploaded_file = st.file_uploader(
#     "Choose a PDF document",
#     type=["pdf"],
# )


# if st.button("Upload and Index PDF"):
#     if uploaded_file is None:
#         st.warning(
#             "Please upload a PDF first."
#         )
#     else:
#         try:
#             with tempfile.NamedTemporaryFile(
#                 suffix=".pdf",
#                 delete=False,
#             ) as temporary_file:

#                 temporary_file.write(
#                     uploaded_file.getvalue()
#                 )

#                 temporary_path = (
#                     temporary_file.name
#                 )

#             try:
#                 with st.spinner(
#                     "Reading PDF and indexing content..."
#                 ):
#                     chunk_count = ingest_pdf(
#                         temporary_path
#                     )

#                 st.success(
#                     f"PDF indexed successfully. "
#                     f"Stored {chunk_count} chunks."
#                 )

#             finally:
#                 Path(temporary_path).unlink(
#                     missing_ok=True
#                 )

#         except Exception as error:
#             st.error(
#                 f"PDF ingestion failed: {error}"
#             )


# # --------------------------------------------------
# # Question answering
# # --------------------------------------------------

# st.divider()

# st.header("3. Ask a Question")

# question = st.text_area(
#     "Enter your question",
#     placeholder=(
#         "Explain the concept of RAG "
#         "using my indexed documents..."
#     ),
# )

# if st.button("Ask Question"):
#     if not question.strip():
#         st.warning(
#             "Please enter a question."
#         )
#     else:
#         try:
#             with st.spinner(
#                 "Searching your sources and generating an answer..."
#             ):
#                 result = answer_question(
#                     question=question.strip(),
#                     k=5,
#                 )

#             st.subheader("Answer")

#             st.markdown(
#                 result["answer"]
#             )

#             if result["sources"]:
#                 st.subheader("Sources")

#                 for source in result["sources"]:
#                     st.markdown(
#                         f"- `{source}`"
#                     )

#         except Exception as error:
#             st.error(
#                 f"Question answering failed: {error}"
#             )




import hashlib

import streamlit as st
from dotenv import load_dotenv

from src.ingestion.ingestion_service import (
    ingest_pdf,
    ingest_website,
)
from src.rag.rag_pipeline import ask_question
from src.vectorstore.vector_repository import get_source_list


load_dotenv()

st.set_page_config(
    page_title="Personalized RAG Learning Assistant",
    page_icon="📚",
    layout="wide",
)

st.title("Personalized RAG Learning Assistant")
st.caption("Level 2 — PDF + Website RAG")


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "last_ingestion" not in st.session_state:
    st.session_state.last_ingestion = None

if "last_answer" not in st.session_state:
    st.session_state.last_answer = None


# --------------------------------------------------
# Source ingestion
# --------------------------------------------------

st.header("Add Knowledge Sources")

pdf_tab, website_tab = st.tabs([
    "Upload PDF",
    "Add Website",
])


# ---------------- PDF ----------------

with pdf_tab:
    uploaded_file = st.file_uploader(
        "Choose a PDF document",
        type=["pdf"],
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()

        file_hash = hashlib.sha256(
            file_bytes
        ).hexdigest()

        st.caption(
            f"Selected file: {uploaded_file.name}"
        )

        if uploaded_file.size > 20 * 1024 * 1024:
            st.error("PDF must be smaller than 20 MB.")

        elif st.button(
            "Process PDF",
            type="primary",
            key="process_pdf",
        ):
            try:
                with st.spinner(
                    "Extracting, chunking and embedding PDF..."
                ):
                    result = ingest_pdf(
                        file_bytes=file_bytes,
                        filename=uploaded_file.name,
                    )

                st.session_state.last_ingestion = {
                    "source": uploaded_file.name,
                    "source_type": "pdf",
                    "file_hash": file_hash,
                    "result": result,
                }

                st.success("PDF processed successfully.")

            except Exception as error:
                st.error("PDF processing failed.")

                with st.expander("Technical details"):
                    st.exception(error)


# ---------------- Website ----------------

with website_tab:
    with st.form("website_form"):
        website_url = st.text_input(
            "Website URL",
            placeholder="https://example.com/article",
        )

        submitted = st.form_submit_button(
            "Process Website",
            type="primary",
        )

    if submitted:
        if not website_url.strip():
            st.warning("Enter a website URL.")

        else:
            try:
                with st.spinner(
                    "Fetching, chunking and embedding website..."
                ):
                    result = ingest_website(
                        website_url
                    )

                st.session_state.last_ingestion = {
                    "source": website_url,
                    "source_type": "website",
                    "result": result,
                }

                st.success("Website processed successfully.")

            except Exception as error:
                st.error("Website processing failed.")

                with st.expander("Technical details"):
                    st.exception(error)


# --------------------------------------------------
# Ingestion result
# --------------------------------------------------

if st.session_state.last_ingestion:
    ingestion = st.session_state.last_ingestion
    result = ingestion["result"]

    st.subheader("Last Ingestion Result")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Documents",
        result["documents"],
    )

    col2.metric(
        "Chunks created",
        result["chunks"],
    )

    col3.metric(
        "Total stored chunks",
        result["total_records"],
    )

    st.caption(
        f"Source: {ingestion['source']}"
    )


# --------------------------------------------------
# Stored sources
# --------------------------------------------------

st.divider()
st.header("Stored Knowledge Sources")

try:
    sources = get_source_list()

    if sources:
        for source in sources:
            source_type = source["source_type"]
            title = source["title"]
            location = source["source"]

            st.write(
                f"**{title}** — {source_type}"
            )
            st.caption(location)

    else:
        st.info("No sources have been processed yet.")

except Exception as error:
    st.error("Unable to load source list.")

    with st.expander("Technical details"):
        st.exception(error)


# --------------------------------------------------
# Question answering
# --------------------------------------------------

st.divider()
st.header("Ask Questions")

with st.form("question_form"):
    question = st.text_input(
        "Your question",
        placeholder="Explain the main concept...",
    )

    top_k = st.slider(
        "Number of chunks to retrieve",
        min_value=1,
        max_value=5,
        value=3,
    )

    ask_submitted = st.form_submit_button(
        "Generate Answer",
        type="primary",
    )


if ask_submitted:
    if not question.strip():
        st.warning("Enter a question.")

    else:
        try:
            with st.spinner(
                "Retrieving context and generating answer..."
            ):
                result = ask_question(
                    question=question,
                    top_k=top_k,
                )

            st.session_state.last_answer = result

        except Exception as error:
            st.error("Unable to generate answer.")

            with st.expander("Technical details"):
                st.exception(error)


# --------------------------------------------------
# Display answer and citations
# --------------------------------------------------

if st.session_state.last_answer:
    result = st.session_state.last_answer

    st.subheader("Answer")
    st.markdown(result["answer"])

    st.subheader("Retrieved Sources")

    if result["sources"]:
        for index, source in enumerate(
            result["sources"],
            start=1,
        ):
            title = source.get("title") or source["source"]
            source_type = source.get("source_type", "unknown")

            with st.expander(
                f"Source {index}: {title}"
            ):
                st.write("Type:", source_type)
                st.write("Source:", source["source"])

                if source_type == "pdf":
                    st.write("Page:", source["page"])

                st.markdown("**Retrieved text:**")
                st.write(source["content"])

                st.caption(
                    f"Vector distance: "
                    f"{source['distance']:.4f}"
                )

    else:
        st.info("No supporting source chunks were retrieved.")
