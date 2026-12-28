import logging
import time
from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.auth import get_current_user, require_project_owner
from app.layers.layer3_retrieval import DocumentRetriever
from app.repositories.firestore_client import get_db
from app.services.analytics import Analytics, get_analytics
from app.services.chat_history import ChatHistory, get_chat_history
from app.services.chat_service import ChatService
from app.services.embedding_service import EmbeddingService, get_embedder

router = APIRouter()
logger = logging.getLogger(__name__)


def get_chat_service(
    db=Depends(get_db),
    embedder: EmbeddingService = Depends(get_embedder),
) -> ChatService:
    """The answer pipeline. Cheap to build: the embedder is shared."""
    return ChatService(DocumentRetriever(db, embedder))


# Simple in-memory rate limiting (per project + IP)
rate_limit_store = defaultdict(list)
RATE_LIMIT = 30
RATE_WINDOW = 60


class ChatMessage(BaseModel):
    message: str
    chat_history: list = []


class ChatResponse(BaseModel):
    response: str
    confidence: float
    grounded: bool


def check_rate_limit(project_id: str, ip: str) -> bool:
    key = f"{project_id}:{ip}"
    now = datetime.now()
    rate_limit_store[key] = [
        ts for ts in rate_limit_store[key]
        if (now - ts).total_seconds() < RATE_WINDOW
    ]
    if len(rate_limit_store[key]) >= RATE_LIMIT:
        return False
    rate_limit_store[key].append(now)
    return True


@router.post("/api/chat/{project_id}", response_model=ChatResponse)
async def chat_with_project(
    project_id: str,
    request: Request,
    message: ChatMessage,
    db=Depends(get_db),
    chat_service: ChatService = Depends(get_chat_service),
    history: ChatHistory = Depends(get_chat_history),
    analytics: Analytics = Depends(get_analytics),
):
    """Public chat endpoint. Answers only from this project's uploaded PDF."""
    start_time = time.time()

    try:
        project_doc = db.collection("projects").document(project_id).get()
        if not project_doc.exists:
            raise HTTPException(status_code=404, detail="Project not found")

        if project_doc.to_dict().get("status") != "ready":
            raise HTTPException(status_code=400, detail="Project is still processing")

        client_ip = request.client.host if request.client else "unknown"
        if not check_rate_limit(project_id, client_ip):
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Max 30 messages per minute.")

        result = await chat_service.process_message(
            message.message,
            message.chat_history,
            project_id=project_id,
        )

        await history.save_message(
            project_id,
            message.message,
            result["response"],
            result["confidence"],
            result["grounded"],
        )

        await analytics.track_message(
            project_id,
            result["confidence"],
            result["grounded"],
            time.time() - start_time,
        )

        return ChatResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/projects/{project_id}/history")
async def read_chat_history(
    project_id: str,
    limit: int = 50,
    user=Depends(get_current_user),
    db=Depends(get_db),
    history: ChatHistory = Depends(get_chat_history),
):
    """Chat history for a project (owner only)"""
    require_project_owner(project_id, user, db)
    messages = await history.get_chat_history(project_id, min(limit, 200))
    return {"projectId": project_id, "messages": messages, "count": len(messages)}


@router.delete("/api/projects/{project_id}/history")
async def clear_chat_history(
    project_id: str,
    user=Depends(get_current_user),
    db=Depends(get_db),
    history: ChatHistory = Depends(get_chat_history),
):
    """Clear chat history for a project (owner only)"""
    require_project_owner(project_id, user, db)
    await history.clear_chat_history(project_id)
    return {"projectId": project_id, "status": "cleared"}
