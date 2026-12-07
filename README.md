# DocuSense

DocuSense lets you upload a PDF, Word or text file, read a summary of it, and ask questions about it in a chat. Answers are written from passages retrieved out of the document itself, and each answer shows the pages it came from.

It is a Streamlit app backed by PostgreSQL with pgvector. Embeddings and answers come from the Gemini API.

## Screenshots

### 1. Landing Page & Document Upload
![Landing Page & Document Upload](screenshots/First.png)

### 2. File Selected & Ready to Process
![File Selected & Ready to Process](screenshots/Second.png)

### 3. Document Processed & Sidebar History
![Document Processed & Sidebar History](screenshots/Third.png)

### 4. Generated Document Summary
![Generated Document Summary](screenshots/Fourth.png)

### 5. Ask Questions (Document Q&A with Sources)
![Ask Questions](screenshots/Fifth.png)

## What it does

- Accepts PDF, DOCX and TXT files and keeps them, along with their metadata, in local storage and PostgreSQL
- Splits each document into chunks, embeds them, and stores the vectors for similarity search
- Answers questions using only the retrieved passages, and says so when the document doesn't contain the answer
- Shows the source passages for every answer, with page number and a relevance score
- Writes a summary (overview, key points, important details) and saves it, so it is only generated once per document
- Keeps a list of every processed document in the sidebar, so you can come back to any of them later

## How it works

**Processing a document**

1. The file is saved under `data/uploads/` and a record is created in the database.
2. Text is extracted page by page and split into chunks of about 1000 characters with a 150 character overlap.
3. Chunks are embedded with `gemini-embedding-001` (768 dimensions) in small batches, with retries and short pauses to stay inside the free-tier limits.
4. Chunks and vectors are written to the `document_chunks` table. If anything fails along the way, the partial chunks are removed and the document is marked as failed.

**Answering a question**

1. The question is embedded with the same model.
2. pgvector returns the five closest chunks of that document by cosine distance.
3. Those passages go to Gemini in a prompt that restricts it to the supplied context.
4. The answer is shown together with the passages it was based on.

**Summarizing**

If a summary is already stored for the document, it is shown straight away. Otherwise the chunks are read in order. Documents up to about 60,000 characters are sent whole. Longer ones are clustered with K-Means on their embeddings, and the chunk closest to each cluster center is kept, so the summary covers the main topics in a single request. For those longer documents, the app tells you how many sections the summary was based on.

## Tech stack

- Python, managed with uv
- Streamlit
- LangChain (document loaders, text splitter, Gemini integrations)
- Google Gemini API for embeddings and chat
- PostgreSQL with pgvector, run through Docker Compose
- scikit-learn and NumPy for the clustering step

## Project layout

```
DocuSense/
├── .streamlit/config.toml        optional theme settings
├── data/uploads/                 uploaded files
├── init/init.sql                 database schema
├── docker-compose.yml
├── pyproject.toml
├── .env
├── screenshots/                  UI screenshots
└── src/docusense/
    ├── main.py                   Streamlit app
    ├── pipeline.py               processing and retrieval
    ├── qa.py                     question answering
    ├── summarizer.py             summaries
    ├── database/
    │   ├── connection.py
    │   └── repositories/
    │       ├── document_repository.py
    │       └── chunk_repository.py
    ├── loaders/document_loader.py
    └── processors/
        ├── text_splitter.py
        └── embedder.py
```

## Running it locally

You need Python (the version in `.python-version`), uv, Docker, and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

Install the dependencies:

```bash
uv sync
```

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_key_here
GEMINI_CHAT_MODEL=model_id_available_to_your_key
```

`GEMINI_CHAT_MODEL` is optional. Which models are available to a free key changes over time, so check the rate-limit page in AI Studio and use one that is listed there. Add the database connection settings to the same file, using the same values as in `docker-compose.yml`. The variable names are the ones read in `src/docusense/database/connection.py`.

Start the database. The schema in `init/init.sql` is applied the first time the container is created:

```bash
docker compose up -d
```

To wipe the database and start over, remove the volume as well:

```bash
docker compose down -v
docker compose up -d
```

Start the app:

```bash
uv run streamlit run src/docusense/main.py
```

Then open the address Streamlit prints, usually http://localhost:8501. Upload a file from the sidebar, press **Process document**, and use the Summary, Ask and Details views.

## Settings worth knowing about

| What | Where | Default |
|---|---|---|
| Chunk size and overlap | `processors/text_splitter.py` | 1000 / 150 characters |
| Embedding model and size | `processors/embedder.py` | gemini-embedding-001, 768 |
| Embedding batch size and pause | `pipeline.py` | 20 chunks, 12 seconds |
| Chunks retrieved per question | `qa.py` (`TOP_K`) | 5 |
| Size limit for whole-document summaries | `summarizer.py` (`MAX_FULL_CHARS`) | 60,000 characters |

The vector size in `init.sql` (`VECTOR(768)`) has to match the embedding size in `embedder.py`. Changing the embedding model or its dimension means updating the table and re-processing existing documents.

## Notes

- On the free Gemini tier, requests are rate limited. Large uploads are slower because of the pauses between batches, and sending many questions quickly can return a 429 error. Waiting a minute is usually enough.
- Google may use content sent through the free tier to improve its products, so don't upload sensitive documents while using it.
- Scanned PDFs with no text layer can't be processed, since there is no OCR.
- Each question is answered on its own. Earlier messages in the chat aren't used as context.