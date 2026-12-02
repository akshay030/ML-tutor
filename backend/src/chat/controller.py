from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.chat.model import Conversation, Message
from src.user.model import User
from src.chat.schemas import ChatRequestSchema, ChatResponseSchema


async def process_chat(
    conversation_id: UUID,
    payload: ChatRequestSchema,
    current_user: User,
    db: AsyncSession,
    graph
):

    # Verify conversation ownership
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )

    conversation = result.scalar_one_or_none()

    if conversation is None:
        raise ValueError("Conversation not found")

    # Fetch previous 10 messages
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(10)
    )

    previous_messages = result.scalars().all()
    previous_messages.reverse()

    history = [
        {
            "role": message.role,
            "content": message.content
        }
        for message in previous_messages
    ]

    # Save current user message
    user_message = Message(
        conversation_id=conversation_id,
        role="user",
        content=payload.content
    )

    db.add(user_message)
    await db.commit()

    # Prepare LangGraph input
    initial_state = {
        "question": payload.content,
        "current_query": payload.content,
        "messages": history,
        "retry_count": 0
    }

    # Invoke LangGraph
    result = await graph.ainvoke(initial_state)

    # Save assistant response
    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=result["answer"]
    )

    conversation.updated_at = datetime.now(timezone.utc)
    db.add(assistant_message)
    await db.commit()

    return ChatResponseSchema(
        content=result["answer"],
        source=result["answer_source"]
    )


async def get_user_conversations(
    current_user: User,
    db: AsyncSession
):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )

    return result.scalars().all()


async def get_conversation_messages(
    conversation_id: UUID,
    current_user: User,
    db: AsyncSession
):
    # Verify conversation ownership
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )

    conversation = result.scalar_one_or_none()

    if conversation is None:
        raise ValueError("Conversation not found")

    # Fetch messages in chronological order
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )

    return result.scalars().all()