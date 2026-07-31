from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from app.api.graph_service import run_standalone_triage
from app.schemas import TriageRequest, TriageResult
from app.security import get_audit_logger, sanitize_text

router = APIRouter(prefix="/triage", tags=["triage"])
logger = logging.getLogger(__name__)


@router.post("", response_model=TriageResult, status_code=status.HTTP_200_OK)
async def triage(request: TriageRequest) -> TriageResult:
    """Clasifica un cuadro clínico a partir de una descripción sintomática."""
    audit = get_audit_logger()
    try:
        result = run_standalone_triage(
            sintomas=request.sintomas,
            edad=request.edad,
            sexo=request.sexo,
            antecedentes=request.antecedentes,
        )
    except RuntimeError as exc:
        logger.error("Error de configuración en /triage: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Servicio LLM no disponible: {exc}",
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error inesperado en /triage")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error clasificando el cuadro clínico.",
        ) from exc

    audit.log(
        event="triage_classification",
        endpoint="/triage",
        input_text=sanitize_text(request.sintomas),
        metadata={
            "triage_level": result.triage.value,
            "priority": result.prioridad.value,
            "specialty": result.especialidadSugerida,
        },
    )
    return result
