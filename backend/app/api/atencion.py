from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from app.api.graph_service import get_atencion_for_session
from app.schemas import AtencionMedica, AtencionRequest
from app.security import get_audit_logger

router = APIRouter(prefix="/atencion", tags=["atencion"])
logger = logging.getLogger(__name__)


@router.post("", response_model=AtencionMedica, status_code=status.HTTP_200_OK)
async def atencion(request: AtencionRequest) -> AtencionMedica:
    """Recupera la atención estructurada de una sesión completada."""
    result = get_atencion_for_session(request.session_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se encontró atención estructurada para la sesión "
                "indicada. Verifica que la conversación haya finalizado."
            ),
        )

    get_audit_logger().log(
        event="atencion_retrieved",
        session_id=request.session_id,
        endpoint="/atencion",
        metadata={"triage_level": result.triage.value},
    )
    return result
