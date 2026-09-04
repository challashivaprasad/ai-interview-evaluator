from app.rag.retriever import retrieve_relevant_chunks
from app.services.groq_service import generate_answer


def generate_rag_answer(
    question: str,
    job_role: str | None = None,
    top_k: int = 5,
) -> dict:

    chunks = retrieve_relevant_chunks(
        query=question,
        top_k=top_k,
        job_role=job_role,
    )

    if not chunks:
        return {
            "question": question,
            "answer": "I could not find relevant information in the knowledge base.",
            "sources": [],
        }

    context_parts = []
    sources = []

    for chunk in chunks:
        context_parts.append(chunk["text"])

        sources.append(
            {
                "source": chunk["source"],
                "score": chunk["score"],
            }
        )

    context = "\n\n".join(context_parts)

    answer = generate_answer(
        question=question,
        context=context,
    )

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
    }