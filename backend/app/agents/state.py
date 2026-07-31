from __future__ import annotations

from typing import Annotated, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class TriageState(TypedDict, total=False):
    """Estado global que atraviesa cada nodo del grafo.

    Los campos marcados con Annotated[..., add_messages] se acumulan; el resto
    se sobreescribe en cada paso.
    """

    # Conversación
    messages: Annotated[List[BaseMessage], add_messages]
    session_id: str
    turn_count: int

    # Extracción sintomática
    symptoms: List[str]
    duration: Optional[str]
    intensity: Optional[str]
    age: Optional[int]
    sex: Optional[str]
    antecedents: Optional[str]
    detected_red_flags: List[str]

    # Decisión de seguimiento
    needs_follow_up: bool
    follow_up_question: str
    follow_up_reason: str

    # Clasificación
    triage_level: Optional[str]
    priority: Optional[str]
    suggested_specialty: Optional[str]
    triage_justification: Optional[str]
    triage_red_flags: List[str]
    protocols_consulted: List[str]

    # Atención estructurada
    clinical_summary: Optional[str]
    reported_symptoms: List[str]
    immediate_recommendations: List[str]

    # Control
    stage: str  # "capture" | "follow_up" | "classify" | "summarize" | "done"
