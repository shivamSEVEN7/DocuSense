from docusense.database.repositories.document_repository import create_document
from docusense.database.repositories.chunk_repository import (
    create_chunk,
    create_chunks,
    get_document_chunks,
)

# Create a test document
document = create_document(
    filename="test.pdf",
    storage_path="data/uploads/test.pdf",
    file_type="pdf",
    file_size=1024
)

document_id = document[0]

# Test single chunk insertion
chunk_id = create_chunk(
    document_id=document_id,
    chunk_index=0,
    content="Machine learning is a subset of artificial intelligence.",
    page_number=1
)

print("Single chunk created:", chunk_id)

# Test batch insertion
chunks = [
    {
        "document_id": document_id,
        "chunk_index": 1,
        "content": "Supervised learning uses labeled datasets.",
        "page_number": 2
    },
    {
        "document_id": document_id,
        "chunk_index": 2,
        "content": "Unsupervised learning identifies hidden patterns.",
        "page_number": 3
    }
]

create_chunks(chunks)

print("Batch chunks created!")

# Retrieve all chunks
saved_chunks = get_document_chunks(document_id)

for chunk in saved_chunks:
    print(chunk)