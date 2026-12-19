from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

EMBEDDING_MODEL = "models/gemini-embedding-001"
EMBEDDING_DIMENSIONS = 1536

embeddings = GoogleGenerativeAIEmbeddings(
    model=EMBEDDING_MODEL,
    task_type="RETRIEVAL_DOCUMENT",
)


def generate_chunks(text: str) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,  # target chunk size (characters)
        chunk_overlap=50,  # overlap between adjacent chunks (characters)
        add_start_index=True,
    )
    return splitter.create_documents([text])


async def generate_embeddings(
    texts: list[str],
    batch_size: int = 50,
) -> list[list[float]]:
    """Embed a list of strings in batches using Gemini embeddings truncated to 1536 dims."""
    if not texts:
        return []

    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        batch_vectors = await embeddings.aembed_documents(
            batch,
            output_dimensionality=EMBEDDING_DIMENSIONS,
        )
        vectors.extend(batch_vectors)
    return vectors
