from app.rag.embeddings import generate_embedding
from app.rag.pinecone_service import search_vectors


def retrieve_relevant_chunks(
    query: str,
    top_k: int = 5,
    job_role: str | None = None,
) -> list[dict]:

    query_embedding = generate_embedding(query)

    results = search_vectors(
        vector=query_embedding,
        top_k=top_k,
        job_role=job_role,
    )

    chunks = []

    for match in results.get("matches", []):
        metadata = match.get("metadata", {})

        chunks.append(
            {
                "id": match.get("id"),
                "score": match.get("score"),
                "text": metadata.get("text", ""),
                "source": metadata.get("source", ""),
                "job_role": metadata.get("job_role", ""),
            }
        )

    return chunks