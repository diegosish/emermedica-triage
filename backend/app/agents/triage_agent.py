from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_factory import get_llm
from app.agents.state import TriageState
from app.agents.symptom_agent import _safe_json_loads
from app.prompts import TRIAGE_CLASSIFIER_PROMPT
from app.rag import ProtocolRetriever

logger = logging.getLogger(__name__)


_VALID_LEVELS = {"I", "II", "III", "IV"}
_VALID_PRIORITIES = {"Emergencia", "Urgente", "Prioritario", "No urgente"}


def _build_retrieval_query(state: TriageState) -> str:
    parts: List[str] = []
    parts.extend(state.get("symptoms") or [])
    if state.get("detected_red_flags"):
        parts.extend(state["detected_red_flags"])
    if state.get("intensity"):
        parts.append(f"intensidad {state['intensity']}")
    if state.get("duration"):
        parts.append(f"duración {state['duration']}")
    return " ".join(parts) if parts else "síntomas generales"


def triage_classifier_node(state: TriageState) -> Dict[str, Any]:
    """Nodo: clasifica el nivel de triage usando RAG."""
    llm = get_llm()
    retriever = ProtocolRetriever()

    query = _build_retrieval_query(state)
    docs = retriever.retrieve(query)
    context = retriever.format_context(docs)
    protocol_titles = retriever.titles(docs)

    payload = {
        "sintomas": state.get("symptoms") or [],
        "duracion": state.get("duration"),
        "intensidad": state.get("intensity"),
        "edad": state.get("age"),
        "sexo": state.get("sex"),
        "antecedentes": state.get("antecedents"),
        "banderas_rojas_detectadas": state.get("detected_red_flags") or [],
    }

    user_content = (
        "PROTOCOLOS DE REFERENCIA:\n"
        f"{context}\n\n"
        "CASO A CLASIFICAR:\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
        "Aplica el sistema de triage y devuelve el JSON solicitado."
    )

    response = llm.invoke(
        [
            SystemMessage(content=TRIAGE_CLASSIFIER_PROMPT),
            HumanMessage(content=user_content),
        ]
    )
    data = _safe_json_loads(response.content)

    level = str(data.get("triage", "")).strip().upper()
    if level not in _VALID_LEVELS:
        logger.warning("Nivel de triage inválido %r, fallback a III", level)
        level = "III"

    priority = str(data.get("prioridad", "")).strip()
    if priority not in _VALID_PRIORITIES:
        priority = {
            "I": "Emergencia",
            "II": "Urgente",
            "III": "Prioritario",
            "IV": "No urgente",
        }[level]

    specialty = (data.get("especialidadSugerida") or "Medicina General").strip()
    justification = (data.get("justificacion") or "").strip()
    triage_red_flags = data.get("banderasRojas") or []
    protocols_consulted = data.get("protocolosConsultados") or protocol_titles

    logger.info(
        "[triage_classifier] level=%s priority=%s specialty=%s",
        level,
        priority,
        specialty,
    )

    return {
        "triage_level": level,
        "priority": priority,
        "suggested_specialty": specialty,
        "triage_justification": justification,
        "triage_red_flags": triage_red_flags,
        "protocols_consulted": protocols_consulted,
        "stage": "classify",
    }
