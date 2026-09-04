from pinecone import Pinecone

from app.config import settings


pc = Pinecone(
    api_key=settings.PINECONE_API_KEY
)

index = pc.Index(
    settings.PINECONE_INDEX_NAME
)


def upsert_vectors(vectors: list[dict]) -> None:
    index.upsert(
        vectors=vectors
    )


def search_vectors(
    vector: list[float],
    top_k: int = 5,
    job_role: str | None = None,
):
    query_kwargs = {
        "vector": vector,
        "top_k": top_k,
        "include_metadata": True,
    }

    if job_role:
        query_kwargs["filter"] = {
            "job_role": job_role,
        }

    return index.query(**query_kwargs)