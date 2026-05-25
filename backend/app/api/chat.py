from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import AsyncGenerator
import json
from app.db.database import get_db
from app.models.conversation import Conversation, Message
from app.models.paper import Paper
from app.api.auth import get_current_user
from app.models.user import User
from app.core.agent import PaperPilotAgent

router = APIRouter()


@router.post("/conversations")
def create_conversation(
    paper_id: str | None = None,
    paper_ids: list[str] | None = None,
    mode: str = "single",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new conversation."""
    title = "New Conversation"
    if paper_id:
        result = db.execute(select(Paper).where(Paper.id == paper_id))
        paper = result.scalar_one_or_none()
        if paper and paper.title:
            title = f"Chat: {paper.title[:50]}..."

    conv = Conversation(
        user_id=current_user.id,
        paper_id=paper_id,
        paper_ids=paper_ids or ([paper_id] if paper_id else []),
        title=title,
        mode=mode,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"id": str(conv.id), "title": conv.title, "mode": conv.mode}


@router.get("/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List user's conversations."""
    result = db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    conversations = result.scalars().all()
    return [
        {
            "id": str(c.id),
            "title": c.title,
            "mode": c.mode,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_messages(conversation_id: str, db: Session = Depends(get_db)):
    """Get conversation messages."""
    result = db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()
    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
            "citations": m.citations,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in messages
    ]


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    content: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a message and get streaming response."""
    result = db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Save user message
    user_msg = Message(conversation_id=conversation.id, role="user", content=content)
    db.add(user_msg)
    db.commit()

    # Get conversation history
    result = db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    history = result.scalars().all()

    # Return streaming response
    async def stream_response() -> AsyncGenerator[str, None]:
        agent = PaperPilotAgent(db)
        full_response = ""
        citations = []
        thinking_steps = []
        input_tokens = 0
        output_tokens = 0

        async for chunk in agent.run(content, conversation, history):
            if chunk["type"] == "content":
                full_response += chunk["text"]
                yield f"data: {json.dumps({'type': 'content', 'text': chunk['text']})}\n\n"
            elif chunk["type"] == "citation":
                citations.append(chunk["data"])
                yield f"data: {json.dumps({'type': 'citation', 'data': chunk['data']})}\n\n"
            elif chunk["type"] == "thinking":
                thinking_steps.append(chunk["data"])
                yield f"data: {json.dumps({'type': 'thinking', 'data': chunk['data']})}\n\n"
            elif chunk["type"] == "usage":
                input_tokens = chunk["input_tokens"]
                output_tokens = chunk["output_tokens"]

        # Save assistant message
        from app.db.database import SessionLocal
        session = SessionLocal()
        assistant_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_response,
            citations=citations,
            thinking_steps=thinking_steps,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        session.add(assistant_msg)
        session.commit()
        session.close()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
