"""
Local AI Assistant API Routes (Sprint 12)
=========================================
Authenticated endpoints wrapping an optional local Ollama instance.
All calls stay strictly inside the host / LAN — no external APIs are used.
"""

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.ai import (
    AIChatRequest,
    AIResponse,
    AIStatusResponse,
    AISummarizeRequest,
)
from app.services import activity as activity_service
from app.services import ai as ai_service

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/status", response_model=AIStatusResponse)
def ai_status(user: User = Depends(get_current_user)):
    """Check whether local AI is enabled and list available Ollama models."""
    return ai_service.get_ai_status()


@router.post("/chat", response_model=AIResponse)
def chat_with_assistant(
    payload: AIChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask the local AI assistant a question, optionally grounded in one file."""
    try:
        result = ai_service.ask_assistant(
            db=db,
            user=user,
            prompt=payload.prompt,
            file_id=payload.file_id,
            model=payload.model,
        )
    except ai_service.AIDisabledError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        )
    except ai_service.AIUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    activity_service.log_activity(
        db=db,
        user_id=user.id,
        action="AI_QUERY",
        item_name=result["file_name"],
        details=f"Local AI query ({len(payload.prompt)} chars, model={result['model']})",
    )
    return result


@router.post("/summarize/{file_id}", response_model=AIResponse)
def summarize_document(
    file_id: int = Path(..., description="ID of the owned text file to summarize"),
    payload: AISummarizeRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Summarize an owned text document using the local Ollama model."""
    model = payload.model if payload else None
    try:
        result = ai_service.summarize_file(
            db=db,
            user=user,
            file_id=file_id,
            model=model,
        )
    except ai_service.AIDisabledError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        )
    except ai_service.AIUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    activity_service.log_activity(
        db=db,
        user_id=user.id,
        action="AI_SUMMARIZE",
        item_name=result["file_name"],
        details=f"Summarized '{result['file_name']}' (model={result['model']})",
    )
    return result
