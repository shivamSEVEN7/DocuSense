from pathlib import Path
from uuid import uuid4

from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader
)

from docusense.database.repositories.document_repository import (
    create_document,
    update_document_status,
    update_document_page_count
)


UPLOAD_DIR = Path("data/uploads")


def load_document(file_name: str, file_bytes: bytes):

    extension = Path(file_name).suffix.lower()

    loaders = {
        ".pdf": PyPDFLoader,
        ".docx": Docx2txtLoader,
        ".txt": TextLoader
    }

    if extension not in loaders:
        raise ValueError("Unsupported document format")

    # Generate a unique directory for each document
    document_folder = UPLOAD_DIR / str(uuid4())
    document_folder.mkdir(parents=True, exist_ok=True)

    # Prevent directory traversal through uploaded filenames
    safe_filename = Path(file_name).name
    file_path = document_folder / safe_filename

    file_path.write_bytes(file_bytes)

    # Save document details in database
    document = create_document(
        filename=safe_filename,
        storage_path=str(file_path),
        file_type=extension.lstrip("."),
        file_size=len(file_bytes)
    )

    document_id = document[0]

    try:
        loader_class = loaders[extension]

        if extension == ".txt":
            loader = loader_class(str(file_path), encoding="utf-8")
        else:
            loader = loader_class(str(file_path))

        documents = loader.load()

        # Preserve original filename in metadata
        for doc in documents:
            doc.metadata["source"] = safe_filename

        # Save extracted page count
        page_count = len(documents) if extension == ".pdf" else None

        update_document_page_count(document_id, page_count)

        update_document_status(document_id, "EXTRACTED")

        return {
            "document_id": document_id,
            "documents": documents
        }

    except Exception as e:
        update_document_status(
            document_id,
            "FAILED",
            str(e)
        )
        raise