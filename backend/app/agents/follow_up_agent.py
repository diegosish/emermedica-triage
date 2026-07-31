from __future__ import annotations

import json
import logging
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_factory import get_llm
from app.agents.state import TriageState
from app.agents.symptom_agent import _safe_json_loads
from app.prompts import FOLLOW_UP_DECIDER_PROMPT

logger = logging.getLogger(__name__)


def follow_up_decider_node(state: TriageState) -> Dict[str, Any]:
    """Nodo: decide si se necesita más información."""
    llm = get_llm()

    # Regla determinística: si hay banderas rojas, no pedimos más info.
    red_flags = state.get("detected_red_flags") or []
    if red_flags:
        logger.info(
            "[follow_up_decider] Bypass: banderas rojas presentes → clasificar"
        )
        return {
            "needs_follow_up": False,
            "follow_up_question": "",
            "follow_up_reason": (
                "Signos de alarma detectados; se procede a clasificación."
            ),
            "stage": "follow_up",
        }

    # Regla determinística: después de 3 turnos con síntomas claros, avanzar.
    turn_count = state.get("turn_count", 0)
    symptoms = state.get("symptoms") or []
    if turn_count >= 3 and symptoms:
        return {
            "needs_follow_up": False,
            "follow_up_question": "",
            "follow_up_reason": (
                "Suficientes turnos con síntomas identificados; se clasifica."
            ),
            "stage": "follow_up",
        }

    payload = {
        "sintomas_detectados": symptoms,
        "duracion": state.get("duration"),
        "intensidad": state.get("intensity"),
        "edad": state.get("age"),
        "sexo": state.get("sex"),
        "turno_actual": turn_count,
        "banderas_rojas": red_flags,
    }

    response = llm.invoke(
        [
            SystemMessage(content=FOLLOW_UP_DECIDER_PROMPT),
            HumanMessage(
                content=(
                    "Información recolectada hasta el momento:\n"
                    f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
                    "Decide si se requiere una pregunta de seguimiento."
                )
            ),
        ]
    )
    data = _safe_json_loads(response.content)

    needs = bool(data.get("necesita_seguimiento", False))
    question = (data.get("pregunta") or "").strip()
    reason = (data.get("razon") or "").strip()

    logger.info(
        "[follow_up_decider] needs=%s question=%r", needs, question[:80]
    )
    return {
        "needs_follow_up": needs,
        "follow_up_question": question,
        "follow_up_reason": reason,
        "stage": "follow_up",
    }
