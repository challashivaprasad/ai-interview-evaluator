from dotenv import load_dotenv

load_dotenv()

from app.rag.chunker import chunk_text
from app.rag.embeddings import generate_embedding
from app.rag.loader import load_documents
from app.rag.pinecone_service import upsert_vectors


def ingest_documents() -> None:
    documents = load_documents()

    if not documents:
        print("No knowledge documents found.")
        return

    vectors = []

    vector_id = 0

    for document in documents:
        chunks = chunk_text(document["content"])

        for chunk_index, chunk in enumerate(chunks):
            embedding = generate_embedding(chunk)

            vectors.append(
                {
                    "id": f"{document['source']}-{chunk_index}",
                    "values": embedding,
                    "metadata": {
                        "source": document["source"],
                        "job_role": document["job_role"],
                        "chunk_index": chunk_index,
                        "text": chunk,
                    },
                }
            )

            vector_id += 1

            print(
                f"Processed: {document['source']} "
                f"| chunk: {chunk_index + 1}/{len(chunks)}"
            )

    upsert_vectors(vectors)

    print(f"\nSuccessfully uploaded {vector_id} vectors to Pinecone.")


if __name__ == "__main__":
    ingest_documents()