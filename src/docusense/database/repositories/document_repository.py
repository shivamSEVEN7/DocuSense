from docusense.database.connection import get_connection

def create_document(
    filename: str,
    storage_path: str,
    file_type: str,
    file_size: int
):
    query = """
        INSERT INTO documents (
            filename,
            storage_path,
            file_type,
            file_size
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id, filename, status, created_at;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (filename, storage_path, file_type, file_size)
            )

            document = cur.fetchone()

    return document


def get_document_by_id(document_id: str):

    query = """
        SELECT *
        FROM documents
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))
            return cur.fetchone()

def update_document_status(
    document_id: str,
    status: str,
    error_message: str = None
):

    query = """
        UPDATE documents
        SET status = %s,
            error_message = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (status, error_message, document_id)
            )

def update_document_page_count(document_id, page_count: int):

    query = """
        UPDATE documents
        SET page_count = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (page_count, document_id))


def get_document_summary(document_id):

    query = """
        SELECT summary
        FROM documents
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (document_id,))
            row = cur.fetchone()
            return row[0] if row else None


def save_document_summary(document_id, summary: str):

    query = """
        UPDATE documents
        SET summary = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (summary, document_id))


def list_documents():
    """Ready documents, newest first.

    Returns tuples: (id, filename, file_type, page_count, file_size, created_at)
    """

    query = """
        SELECT id, filename, file_type, page_count, file_size, created_at
        FROM documents
        WHERE status = 'READY'
        ORDER BY created_at DESC;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()