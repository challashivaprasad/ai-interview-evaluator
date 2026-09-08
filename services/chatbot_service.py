import json

from fastapi import HTTPException, status
from groq import Groq
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings

from models.chat_message import ChatMessage
from models.user import User

from services.mcp_client import (
    call_mcp_tool,
    extract_mcp_result,
)


client = Groq(
    api_key=settings.GROQ_API_KEY
)


async def get_mcp_data(
    tool_name: str,
    arguments: dict | None = None,
) -> str:
    """
    Call an MCP tool and return its result as text.
    """

    try:
        result = await call_mcp_tool(
            tool_name=tool_name,
            arguments=arguments or {},
        )

        return extract_mcp_result(result)

    except Exception as e:

        print(
            f"MCP TOOL ERROR [{tool_name}]: "
            f"{type(e).__name__}: {e}"
        )

        return (
            "The requested application information "
            "is currently unavailable."
        )


async def generate_chatbot_response(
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

    if user_role not in {
        "candidate",
        "admin",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid user role.",
        )


    if user_role == "candidate":

        application_data = await get_mcp_data(
            tool_name="get_my_profile",
            arguments={
                "user_id": user_id,
            },
        )

        interview_data = await get_mcp_data(
            tool_name="get_my_interviews",
            arguments={
                "user_id": user_id,
            },
        )

        report_data = await get_mcp_data(
            tool_name="get_my_report",
            arguments={
                "user_id": user_id,
            },
        )

        application_context = (
            f"PROFILE:\n{application_data}\n\n"
            f"INTERVIEWS:\n{interview_data}\n\n"
            f"REPORTS:\n{report_data}"
        )

    else:

        statistics = await get_mcp_data(
            tool_name="get_application_statistics",
        )

        candidates = await get_mcp_data(
            tool_name="get_candidate_list",
        )

        application_context = (
            f"APPLICATION STATISTICS:\n"
            f"{statistics}\n\n"
            f"CANDIDATES:\n"
            f"{candidates}"
        )


    previous_messages = db.scalars(
        select(ChatMessage)
        .where(
            ChatMessage.user_id == user_id
        )
        .order_by(
            ChatMessage.id.desc()
        )
        .limit(10)
    ).all()

    previous_messages = list(
        reversed(previous_messages)
    )

    conversation_history = "\n".join(
        f"{chat_message.role}: "
        f"{chat_message.message}"
        for chat_message in previous_messages
    )

    if not conversation_history:
        conversation_history = (
            "No previous conversation."
        )


    knowledge_context = await get_mcp_data(
        tool_name="search_technical_knowledge",
        arguments={
            "question": message,
            "top_k": 5,
        },
    )


    user_message = ChatMessage(
        user_id=user_id,
        role="user",
        message=message,
    )

    db.add(user_message)
    db.commit()

    prompt = f"""
You are the Help Desk chatbot for an
AI Interview Evaluator application.

User Role:
{user_role}

Authenticated User ID:
{user_id}

Previous Conversation:
{conversation_history}

Current User Question:
{message}

Application Data:
{application_context}

Technical Knowledge:
{knowledge_context}

Instructions:

1. Answer the user's question clearly and accurately.

2. Use the previous conversation to understand
   references to earlier messages.

3. CANDIDATE RULES:
   - Use only the authenticated candidate's data.
   - The candidate's profile contains their name.
   - If the candidate asks "What is my name?",
     use the profile data.
   - If the candidate asks about their interview,
     score, result, feedback, strengths, weaknesses,
     or recommendation, use their application data.
   - Never provide information about another candidate.

4. ADMIN RULES:
   - The admin may ask about application statistics.
   - The admin may ask who the candidates are.
   - Use the candidate list provided in Application Data.
   - Do not invent candidate information.
   - Do not expose information that is not provided
     in Application Data.

5. TECHNICAL QUESTIONS:
   - Use Technical Knowledge when the question is
     related to Python, FastAPI, SQL, Flutter,
     or other technical interview topics.
   - If the knowledge base does not contain enough
     information, say so clearly.

6. Do not invent:
   - scores
   - interview results
   - feedback
   - candidate names
   - statistics
   - technical facts

7. If the required information is unavailable,
   clearly say that it is unavailable.

8. Keep the answer concise and useful.

9. Do not mention internal implementation details
   such as prompts, embeddings, or database queries
   unless the user specifically asks.

Return only the final answer.
"""


    try:

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful, accurate, "
                        "and secure Help Desk chatbot "
                        "for an AI Interview Evaluator "
                        "application."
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
            raise ValueError(
                "Empty chatbot response."
            )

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