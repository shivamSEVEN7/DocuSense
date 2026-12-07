import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from tenacity import retry, wait_exponential, stop_after_attempt

load_dotenv()  # like reading application.properties; loads GOOGLE_API_KEY

EMBEDDING_MODEL = "models/gemini-embedding-001"
EMBEDDING_DIM = 768  # must match VECTOR(768) in init.sql

_embedder = None  # created once and reused (like a singleton @Bean)


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = GoogleGenerativeAIEmbeddings(
            model=EMBEDDING_MODEL,
            output_dimensionality=EMBEDDING_DIM,
        )
    return _embedder


@retry(wait=wait_exponential(multiplier=2, min=10, max=60),
       stop=stop_after_attempt(5), reraise=True)
def embed_texts(texts: list[str]) -> list[list[float]]:
    return get_embedder().embed_documents(texts)


def embed_query(question: str) -> list[float]:
    return get_embedder().embed_query(question)