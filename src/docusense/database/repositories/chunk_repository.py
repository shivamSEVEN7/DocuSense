from docusense.database.connection import get_connection
from psycopg.types.json import Jsonb


def _vector(embedding):
    """Convert a Python list of floats into pgvector's text format: '[0.1,0.2,...]'."""
    if embedding is None:
        return None
    return "[" + ",".join(str(x) for x in embedding) + "]"


def create_chunk(
    document_id,
    chunk_index: int,
    content: str,
    page_number: int = None,
    embedding: list = None,
    metadata: dict = None
):
    query = """
        INSERT INTO document_chunks (
            document_id,
            chunk_index,
            content,
            page_number,
            embedding,
            metadata
        )
        VALUES (%s, %s, %s, %s, %s::vector, %s)
        RETURNING id;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    document_id,
                    chunk_index,
                    content,
                    page_number,
                    _vector(embedding),
                    Jsonb(metadata or {})
                )
            )

            return cur.fetchone()[0]


def create_chunks(chunks: list[dict]):

    if not chunks:
        return

    query = """
        INSERT INTO document_chunks (
            document_id,
            chunk_index,
            content,
            page_number,
            embedding,
            metadata
        )
        VALUES (%s, %s, %s, %s, %s::vector, %s);
    """

    values = [
        (
            chunk["document_id"],
            chunk["chunk_index"],
            chunk["content"],
            chunk.get("page_number"),
            _vector(chunk.get("embedding")),
            Jsonb(chunk.get("metadata") or {})
        )
        for chunk in chunks
    ]

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(query, values)


def get_document_chunks(document_id):

    query = """
        SELECT *
        FROM document_chunks
        WHERE document_id = %s
        ORDER BY chunk_index;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))
            return cur.fetchall()


def search_similar_chunks(document_id, query_embedding: list, limit: int = 5):
    """
    Find the chunks of one document closest to the query embedding.

    Returns tuples: (id, chunk_index, content, page_number, similarity)
    Similarity is 1 - cosine distance, so higher means more similar.
    """

    query = """
        SELECT
            id,
            chunk_index,
            content,
            page_number,
            1 - (embedding <=> %s::vector) AS similarity
        FROM document_chunks
        WHERE document_id = %s
          AND embedding IS NOT NULL
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
    """

    vector = _vector(query_embedding)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (vector, document_id, vector, limit))
            return cur.fetchall()


def delete_document_chunks(document_id):

    query = """
        DELETE FROM document_chunks
        WHERE document_id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))