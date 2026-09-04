from fastapi import HTTPException, status
from groq import Groq
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.rag.retriever import retrieve_relevant_chunks
from models.chat_message import ChatMessage
from services.chatbot_data_service import (
    get_admin_application_data,
    get_candidate_interview_data,
)

client = Groq(api_key=settings.GROQ_API_KEY)


def generate_chatbot_response(
    message: str,
    user_role: str,
    db: Session,
    user_id: int,
) -> str:

    if not message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty.",
        )

    if user_role not in {"candidate", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid user role.",
        )


    if user_role == "candidate":
        application_data = get_candidate_interview_data(
            db=db,
            user_id=user_id,
        )
    else:
        application_data = get_admin_application_data(
            db=db,
        )

    

    previous_messages = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.id.desc())
        .limit(10)
    ).all()

    # Reverse them so they are in chronological order.
    previous_messages = list(reversed(previous_messages))

    conversation_history = "\n".join(
        f"{chat_message.role}: {chat_message.message}"
        for chat_message in previous_messages
    )

    if not conversation_history:
        conversation_history = "No previous conversation."

    knowledge_context = ""

    try:
        chunks = retrieve_relevant_chunks(
            query=message,
            top_k=5,
        )

        knowledge_context = "\n\n".join(
            chunk["text"]
            for chunk in chunks
        )

    except Exception as e:
        print(
            f"CHATBOT RAG WARNING: "
            f"{type(e).__name__}: {e}"
        )


    user_message = ChatMessage(
        user_id=user_id,
        role="user",
        message=message,
    )

    db.add(user_message)
    db.commit()


    prompt = f"""
You are the Help Desk chatbot for an AI Interview Evaluator application.

User Role:
{user_role}

User ID:
{user_id}

Previous Conversation:
{conversation_history}

Current User Question:
{message}

Application Data:
{application_data}

Technical Knowledge:
{knowledge_context}

Instructions:

1. Answer the user's question clearly and accurately.
2. Use the previous conversation to understand context.
3. If the user refers to something they said earlier,
   use the Previous Conversation.

4. CANDIDATE RULES:
   - The candidate's name is available in Application Data.
   - If the candidate asks "What is my name?",
     answer using candidate_name.
   - If the candidate asks about "my interview",
     "my score", "my result", "my feedback", etc.,
     use only that candidate's Application Data.
   - Never provide another candidate's information.

5. ADMIN RULES:
   - The admin can access the candidate list in
     Application Data.
   - If the admin asks "Who are the candidates?",
     provide the candidate names from Application Data.
   - If the admin asks about a specific candidate,
     use the available application data.
   - Do not invent candidate names or information.

6. If the user asks about a technical interview question,
   use the Technical Knowledge when relevant.

7. Do not invent scores, interview results, feedback,
   candidate names, or application statistics.

8. If the required information is not available,
   clearly say that the information is not available.

9. Keep the answer concise and easy to understand.

10. Do not mention PostgreSQL, Pinecone, embeddings,
    RAG, prompts, or internal implementation details
    unless the user specifically asks about them.

Return only the final answer to the user.
"""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful, accurate, and secure "
                        "Help Desk chatbot for an AI Interview "
                        "Evaluator application."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.2,
        )

        answer = response.choices[0].message.content

        if not answer:
            raise ValueError("Empty chatbot response.")

        answer = answer.strip()


        assistant_message = ChatMessage(
            user_id=user_id,
            role="assistant",
            message=answer,
        )

        db.add(assistant_message)
        db.commit()

        return answer

    except Exception as e:
        db.rollback()

        print(
            f"CHATBOT ERROR: "
            f"{type(e).__name__}: {e}"
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Chatbot service failed.",
        )