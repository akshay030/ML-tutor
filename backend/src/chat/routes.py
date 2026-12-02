from uuid import UUID

from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from src.chat.schemas import ConversationResponseSchema
from src.chat.controller import get_user_conversations
from src.database import get_db
from src.user.model import User
from src.user.dependencies import get_current_user
from src.chat.schemas import MessageResponseSchema
from src.chat.controller import get_conversation_messages
from src.chat.model import Conversation
from src.chat.schemas import ChatRequestSchema, ChatResponseSchema
from src.chat.controller import process_chat
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


@router.post("/conversations")
async def create_conversation(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    conversation = Conversation(
        user_id=current_user.id,
        title="New Chat"
    )

    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)

    return {
        "id": str(conversation.id),
        "title": conversation.title
    }


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatResponseSchema
)
async def send_message(
    conversation_id: UUID,
    payload: ChatRequestSchema,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        return await process_chat(
            conversation_id=conversation_id,
            payload=payload,
            current_user=current_user,
            db=db,
            graph=request.app.state.graph
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:
        logger.exception("Chat endpoint failed")

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Failed to process chat message"
    )

@router.get(
    "/conversations",
    response_model=list[ConversationResponseSchema]
)
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    conversations = await get_user_conversations(
        current_user=current_user,
        db=db
    )

    return [
        ConversationResponseSchema(
            id=str(conversation.id),
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at
        )
        for conversation in conversations
    ]

@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponseSchema]
)
async def list_messages(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        messages = await get_conversation_messages(
            conversation_id=conversation_id,
            current_user=current_user,
            db=db
        )

        return [
            MessageResponseSchema(
                id=str(message.id),
                role=message.role,
                content=message.content,
                created_at=message.created_at
            )
            for message in messages
        ]

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )



