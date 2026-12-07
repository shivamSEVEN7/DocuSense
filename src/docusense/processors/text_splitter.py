from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 1000      # characters per chunk
CHUNK_OVERLAP = 150    # characters shared between neighbouring chunks


def get_splitter(
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],  # try big breaks first
        add_start_index=True,                      # adds metadata["start_index"]
    )


def split_documents(
    docs: list[Document],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    start_index: int = 0,
) -> list[Document]:
    """Split loaded pages/sections into chunks.

    start_index lets you keep chunk numbering continuous when you
    process a file in batches (e.g. 10 pages at a time).
    """
    splitter = get_splitter(chunk_size, chunk_overlap)
    chunks = splitter.split_documents(docs)

    # drop empty or whitespace-only chunks (common in PDFs)
    chunks = [c for c in chunks if c.page_content.strip()]

    for i, chunk in enumerate(chunks, start=start_index):
        chunk.metadata["chunk_index"] = i

    return chunks