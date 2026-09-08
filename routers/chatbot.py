from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from models.user import User

from app.security import get_current_user

from services.chatbot_service import (
    generate_chatbot_response,
)


router = APIRouter(
    prefix="/chatbot",
    tags=["Chatbot"],
)


@router.post("/chat")
async def chat(
    message: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    answer = await generate_chatbot_response(
        message=message,
        user_role=current_user.role,
        db=db,
        user_id=current_user.id,
    )

    return {
        "message": message,
        "role": current_user.role,
        "answer": answer,
    }