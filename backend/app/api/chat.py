from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from app.api.graph_service import run_chat_turn
from app.schemas import ChatRequest, ChatResponse
from app.security import get_audit_logger, sanitize_text

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat(request: ChatRequest) -> ChatResponse:
    """Recibe un mensaje del paciente y devuelve la respuesta del asistente.

    Si aún falta información, `needs_more_info=True` y se devuelve una
    pregunta de seguimiento. Si ya hay información suficiente,
    `is_complete=True` y se devuelven `triage` + `atencion`.
    """
    audit = get_audit_logger()
    try:
        response = run_chat_turn(request.session_id, request.message)
    except RuntimeError as exc:
        # Faltan credenciales del LLM (u otra causa esperable)
        logger.error("Error de configuración en /chat: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Servicio LLM no disponible: {exc}",
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error inesperado en /chat")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error procesando el mensaje.",
        ) from exc

    audit.log(
        event="chat_turn",
        session_id=response.session_id,
        endpoint="/chat",
        input_text=sanitize_text(request.message),
        metadata={
            "turn": response.turn,
            "needs_more_info": response.needs_more_info,
            "is_complete": response.is_complete,
            "triage_level": response.triage.triage if response.triage else None,
        },
    )
    return response
