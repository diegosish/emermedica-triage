from __future__ import annotations

import json
import logging
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_factory import get_llm
from app.agents.state import TriageState
from app.prompts import SYMPTOM_EXTRACTOR_PROMPT

logger = logging.getLogger(__name__)


def _safe_json_loads(raw: str) -> Dict[str, Any]:
    """Extrae JSON aunque el modelo lo envuelva en ```json ... ```."""
    txt = raw.strip()
    if txt.startswith("```"):
        # Quita fences
        lines = txt.splitlines()
        txt = "\n".join(l for l in lines if not l.startswith("```"))
    try:
        return json.loads(txt)
    except json.JSONDecodeError as exc:
        logger.warning("Falló parseo de JSON del extractor: %s | Raw: %s", exc, raw[:200])
        return {}


def symptom_extractor_node(state: TriageState) -> Dict[str, Any]:
    """Nodo del grafo: extrae síntomas estructurados de la conversación."""
    llm = get_llm()

    # Reconstruimos el historial legible para el modelo.
    conversation_text = "\n".join(
        f"{'Paciente' if m.type == 'human' else 'Asistente'}: {m.content}"
        for m in state.get("messages", [])
    )

    prompt = (
        f"Conversación hasta ahora:\n\n{conversation_text}\n\n"
        "Extrae la información estructurada siguiendo el formato indicado."
    )

    response = llm.invoke(
        [
            SystemMessage(content=SYMPTOM_EXTRACTOR_PROMPT),
            HumanMessage(content=prompt),
        ]
    )
    data = _safe_json_loads(response.content)

    updates: Dict[str, Any] = {
        "symptoms": data.get("sintomas") or [],
        "duration": data.get("duracion"),
        "intensity": data.get("intensidad"),
        "age": data.get("edad"),
        "sex": data.get("sexo"),
        "antecedents": data.get("antecedentes"),
        "detected_red_flags": data.get("signos_alarma_detectados") or [],
        "stage": "capture",
    }
    logger.info(
        "[symptom_extractor] symptoms=%s red_flags=%s",
        updates["symptoms"],
        updates["detected_red_flags"],
    )
    return updates
