from groq import Groq

from app.config import settings


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def generate_answer(
    question: str,
    context: str,
) -> str:

    prompt = f"""
You are an AI assistant for an interview evaluation system.

Answer the user's question using the provided knowledge context.

Rules:
1. Use the provided context as the primary source of information.
2. Do not invent information that is not supported by the context.
3. If the context does not contain enough information, clearly say that the knowledge base does not contain enough information.
4. Give a clear and technically accurate answer.
5. Keep the answer concise but useful.

Knowledge Context:
{context}

User Question:
{question}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful technical interview assistant.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content