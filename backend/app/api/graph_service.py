from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from uuid import uuid4

from langchain_core.messages import HumanMessage

from app.agents.graph import build_graph
from app.schemas import (
    AtencionMedica,
    ChatResponse,
    Priority,
    TriageLevel,
    TriageResult,
)

logger = logging.getLogger(__name__)


def _generate_session_id() -> str:
    return uuid4().hex


def _build_state_from_result(result: Dict[str, Any]) -> Dict[str, Any]:
    return result


def _extract_assistant_message(state: Dict[str, Any]) -> str:
    """Elige el mensaje de respuesta según el estado final."""
    if state.get("needs_follow_up"):
        q = state.get("follow_up_question", "").strip()
        if q:
            return q
        return "¿Podrías darme un poco más de detalle sobre lo que sientes?"

    # Se completó el flujo
    level = state.get("triage_level")
    priority = state.get("priority")
    specialty = state.get("suggested_specialty")
    if level and priority:
        return (
            f"Gracias por la información. Con base en lo que me cuentas, tu "
            f"nivel de atención es Triage {level} ({priority}). "
            f"Te recomiendo consulta por {specialty}. "
            "Recuerda que esta clasificación es de apoyo; un profesional de "
            "la salud realizará la valoración definitiva."
        )
    return "Estoy procesando tu información."


def _to_triage_result(state: Dict[str, Any]) -> Optional[TriageResult]:
    if not state.get("triage_level"):
        return None
    return TriageResult(
        triage=TriageLevel(state["triage_level"]),
        prioridad=Priority(state["priority"]),
        especialidadSugerida=state.get("suggested_specialty", "Medicina General"),
        justificacion=state.get("triage_justification", ""),
        banderasRojas=state.get("triage_red_flags") or [],
        protocolosConsultados=state.get("protocols_consulted") or [],
    )


def _to_atencion(state: Dict[str, Any]) -> Optional[AtencionMedica]:
    if not state.get("clinical_summary"):
        return None
    return AtencionMedica(
        triage=TriageLevel(state["triage_level"]),
        prioridad=Priority(state["priority"]),
        especialidadSugerida=state.get("suggested_specialty", "Medicina General"),
        resumenClinico=state["clinical_summary"],
        sintomasReportados=state.get("reported_symptoms") or state.get("symptoms") or [],
        banderasRojas=state.get("triage_red_flags") or [],
        recomendacionesInmediatas=state.get("immediate_recommendations") or [],
    )


def run_chat_turn(session_id: Optional[str], user_message: str) -> ChatResponse:
    """Ejecuta un turno de conversación completo a través del grafo."""
    session_id = session_id or _generate_session_id()
    graph = build_graph()

    config = {"configurable": {"thread_id": session_id}}

    # Recuperamos el estado previo (si existe) para incrementar turn_count.
    try:
        prev = graph.get_state(config)
        prev_turn = (prev.values or {}).get("turn_count", 0)
    except Exception:  # noqa: BLE001
        prev_turn = 0

    inputs = {
        "messages": [HumanMessage(content=user_message)],
        "session_id": session_id,
        "turn_count": prev_turn + 1,
    }

    final_state = graph.invoke(inputs, config=config)
    assistant_msg = _extract_assistant_message(final_state)

    triage = _to_triage_result(final_state)
    atencion = _to_atencion(final_state)
    is_complete = triage is not None and atencion is not None

    return ChatResponse(
        session_id=session_id,
        assistant_message=assistant_msg,
        needs_more_info=bool(final_state.get("needs_follow_up")),
        is_complete=is_complete,
        triage=triage,
        atencion=atencion,
        turn=prev_turn + 1,
    )


def run_standalone_triage(sintomas: str, edad: Optional[int], sexo: Optional[str],
                          antecedentes: Optional[str]) -> TriageResult:
    """Ejecuta el clasificador con un contexto de un solo turno (sin memoria)."""
    session_id = f"standalone-{uuid4().hex[:12]}"
    graph = build_graph()
    config = {"configurable": {"thread_id": session_id}}

    prefix_parts = []
    if edad is not None:
        prefix_parts.append(f"Edad: {edad} años.")
    if sexo:
        prefix_parts.append(f"Sexo: {sexo}.")
    if antecedentes:
        prefix_parts.append(f"Antecedentes: {antecedentes}.")
    context_prefix = " ".join(prefix_parts)
    combined = (context_prefix + " " + sintomas).strip()

    inputs = {
        "messages": [HumanMessage(content=combined)],
        "session_id": session_id,
        "turn_count": 3,  # forzamos que no pida seguimiento
    }
    final_state = graph.invoke(inputs, config=config)
    triage = _to_triage_result(final_state)
    if triage is None:
        # Fallback defensivo
        triage = TriageResult(
            triage=TriageLevel.III,
            prioridad=Priority.PRIORITARIO,
            especialidadSugerida="Medicina General",
            justificacion="No fue posible clasificar con precisión; "
                          "se asigna prioritario por defecto.",
            banderasRojas=[],
            protocolosConsultados=[],
        )
    return triage


def get_atencion_for_session(session_id: str) -> Optional[AtencionMedica]:
    """Devuelve la atención estructurada asociada a una sesión."""
    graph = build_graph()
    config = {"configurable": {"thread_id": session_id}}
    try:
        snapshot = graph.get_state(config)
    except Exception as exc:  # noqa: BLE001
        logger.error("No se pudo obtener estado de sesión %s: %s", session_id, exc)
        return None
    values = snapshot.values if snapshot else None
    if not values:
        return None
    return _to_atencion(values)
