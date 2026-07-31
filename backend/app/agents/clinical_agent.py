from __future__ import annotations

import json
import logging
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_factory import get_llm
from app.agents.state import TriageState
from app.agents.symptom_agent import _safe_json_loads
from app.prompts import CLINICAL_SUMMARIZER_PROMPT

logger = logging.getLogger(__name__)


def clinical_summarizer_node(state: TriageState) -> Dict[str, Any]:
    llm = get_llm()

    payload = {
        "sintomas": state.get("symptoms") or [],
        "duracion": state.get("duration"),
        "intensidad": state.get("intensity"),
        "edad": state.get("age"),
        "sexo": state.get("sex"),
        "antecedentes": state.get("antecedents"),
        "banderas_rojas": (
            state.get("triage_red_flags") or state.get("detected_red_flags") or []
        ),
        "triage_asignado": state.get("triage_level"),
        "prioridad": state.get("priority"),
        "especialidad_sugerida": state.get("suggested_specialty"),
        "justificacion_triage": state.get("triage_justification"),
    }

    response = llm.invoke(
        [
            SystemMessage(content=CLINICAL_SUMMARIZER_PROMPT),
            HumanMessage(
                content=(
                    "CASO CLÍNICO:\n"
                    f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
                    "Genera el resumen estructurado."
                )
            ),
        ]
    )
    data = _safe_json_loads(response.content)

    result = {
        "clinical_summary": (data.get("resumenClinico") or "").strip(),
        "reported_symptoms": data.get("sintomasReportados") or state.get("symptoms") or [],
        "immediate_recommendations": data.get("recomendacionesInmediatas") or [],
        "triage_red_flags": (
            data.get("banderasRojas") or state.get("triage_red_flags") or []
        ),
        "stage": "done",
    }
    logger.info(
        "[clinical_summarizer] summary_len=%d recs=%d",
        len(result["clinical_summary"]),
        len(result["immediate_recommendations"]),
    )
    return result
