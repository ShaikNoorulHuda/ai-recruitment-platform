from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import ChatMessage
from app.models.schemas import ChatMessageOut, ChatRequest
from app.platform.permissions import require_permission
from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[ChatMessageOut], dependencies=[Depends(require_permission("ai.use"))])
def history(db: Session = Depends(get_db)):
    return db.query(ChatMessage).order_by(ChatMessage.created_at.asc()).limit(100).all()


@router.post("", response_model=list[ChatMessageOut], dependencies=[Depends(require_permission("ai.use"))])
def send(payload: ChatRequest, db: Session = Depends(get_db)):
    user_msg = ChatMessage(role="user", content=payload.message)
    db.add(user_msg)
    db.flush()
    reply = chat_service.answer(db, payload.message)
    ai_msg = ChatMessage(role="assistant", content=reply)
    db.add(ai_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)
    return [user_msg, ai_msg]


@router.delete("", dependencies=[Depends(require_permission("ai.use"))])
def clear(db: Session = Depends(get_db)):
    db.query(ChatMessage).delete()
    db.commit()
    return {"ok": True}
