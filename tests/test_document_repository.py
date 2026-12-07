from docusense.database.repositories.document_repository import (
    create_document,
    get_document_by_id
)


document = create_document(
    filename="machine_learning.pdf",
    storage_path="data/uploads/machine_learning.pdf",
    file_type="pdf",
    file_size=102400
)

print("Created Document:", document)

document_id = document[0]

saved_document = get_document_by_id(document_id)

print("Retrieved Document:", saved_document)