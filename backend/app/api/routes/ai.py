"""AI Copilot routes."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import NotFoundError, PermissionDeniedError
from app.database.session import get_db
from app.models import Conversation, Dataset, Message, User
from app.schemas import ChatRequest, ChatResponse
from app.services import datasets as dataset_service
from app.services.ai import copilot

router = APIRouter(prefix="/ai", tags=["ai"])


def _owned_dataset(db: Session, user: User, dataset_id: str) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset not found.")
    if dataset.user_id != user.id:
        raise PermissionDeniedError("You do not have access to this dataset.")
    return dataset


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatResponse:
    dataset = _owned_dataset(db, user, payload.dataset_id)
    df = dataset_service.load_frame(dataset)

    if payload.conversation_id:
        conversation = db.get(Conversation, payload.conversation_id)
        if conversation is None or conversation.user_id != user.id:
            raise NotFoundError("Conversation not found.")
    else:
        conversation = Conversation(
            dataset_id=dataset.id,
            user_id=user.id,
            title=payload.question[:60],
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    db.add(Message(conversation_id=conversation.id, role="user", content=payload.question))
    db.commit()

    outcome = copilot.answer(df, payload.question)
    db.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content=outcome["answer"],
            payload_json=json.dumps(
                {"plan": outcome.get("plan"), "chart": outcome.get("chart")}
            ),
        )
    )
    db.commit()

    return ChatResponse(
        conversation_id=conversation.id,
        answer=outcome["answer"],
        plan=outcome.get("plan") or {},
        result=outcome.get("result") or {},
        chart=outcome.get("chart"),
        used_llm=outcome.get("used_llm", False),
        reasoning=outcome.get("reasoning", ""),
    )


@router.get("/history")
def history(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[dict]:
    convs = db.scalars(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
        .limit(100)
    )
    return [
        {
            "id": c.id,
            "dataset_id": c.dataset_id,
            "title": c.title,
            "created_at": c.created_at,
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}")
def conversation_detail(
    conversation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != user.id:
        raise NotFoundError("Conversation not found.")
    msgs = db.scalars(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)
    )
    return {
        "id": conv.id,
        "dataset_id": conv.dataset_id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "payload": json.loads(m.payload_json or "{}"),
                "created_at": m.created_at,
            }
            for m in msgs
        ],
    }


@router.get("/datasets/{dataset_id}/suggested-questions")
def suggested_questions(
    dataset_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    dataset = _owned_dataset(db, user, dataset_id)
    return {"questions": copilot.suggested_questions(dataset_service.load_frame(dataset))}
