import time

from docusense.loaders.document_loader import load_document
from docusense.processors.text_splitter import split_documents
from docusense.processors.embedder import embed_texts, embed_query
from docusense.database.repositories.document_repository import update_document_status
from docusense.database.repositories.chunk_repository import (
    create_chunks,
    delete_document_chunks,
    search_similar_chunks,
)

BATCH_SIZE = 20       # ~5K tokens per request
PAUSE_SECONDS = 12    # keeps the free tier under ~30K tokens/min


def _to_rows(document_id, chunks, vectors):
    rows = []
    for chunk, vector in zip(chunks, vectors):
        page = chunk.metadata.get("page")  # PyPDF pages start at 0
        rows.append({
            "document_id": document_id,
            "chunk_index": chunk.metadata["chunk_index"],
            "content": chunk.page_content,
            "page_number": page + 1 if page is not None else None,
            "embedding": vector,
            "metadata": chunk.metadata,
        })
    return rows


def process_document(file_name, file_bytes, on_progress=None):
    result = load_document(file_name, file_bytes)   # marks FAILED itself on error
    document_id = result["document_id"]

    try:
        chunks = split_documents(result["documents"])
        if not chunks:
            raise ValueError("No extractable text found in this document")

        total = len(chunks)
        for start in range(0, total, BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            vectors = embed_texts([c.page_content for c in batch])
            create_chunks(_to_rows(document_id, batch, vectors))   # saved per batch

            done = min(start + BATCH_SIZE, total)
            if on_progress:                                        # like a callback
                on_progress(done, total)
            if done < total:
                time.sleep(PAUSE_SECONDS)

        update_document_status(document_id, "READY")
        return {"document_id": document_id,
                "documents": result["documents"],
                "chunk_count": total}

    except Exception as e:
        delete_document_chunks(document_id)   # remove partial data
        update_document_status(document_id, "FAILED", str(e))
        raise


def retrieve(document_id, question: str, k: int = 5):
    return search_similar_chunks(document_id, embed_query(question), k)