from __future__ import annotations

import logging
from functools import lru_cache
from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.clinical_agent import clinical_summarizer_node
from app.agents.follow_up_agent import follow_up_decider_node
from app.agents.state import TriageState
from app.agents.symptom_agent import symptom_extractor_node
from app.agents.triage_agent import triage_classifier_node

logger = logging.getLogger(__name__)


def _route_after_follow_up(state: TriageState) -> Literal["classify", "end"]:
    """Ruta condicional: seguimos con clasificación o terminamos el turno."""
    if state.get("needs_follow_up"):
        return "end"
    return "classify"


@lru_cache(maxsize=1)
def build_graph():
    """Construye y compila el grafo multiagente."""
    workflow = StateGraph(TriageState)

    workflow.add_node("symptom_extractor", symptom_extractor_node)
    workflow.add_node("follow_up_decider", follow_up_decider_node)
    workflow.add_node("triage_classifier", triage_classifier_node)
    workflow.add_node("clinical_summarizer", clinical_summarizer_node)

    workflow.add_edge(START, "symptom_extractor")
    workflow.add_edge("symptom_extractor", "follow_up_decider")
    workflow.add_conditional_edges(
        "follow_up_decider",
        _route_after_follow_up,
        {
            "classify": "triage_classifier",
            "end": END,
        },
    )
    workflow.add_edge("triage_classifier", "clinical_summarizer")
    workflow.add_edge("clinical_summarizer", END)

    checkpointer = MemorySaver()
    compiled = workflow.compile(checkpointer=checkpointer)
    logger.info("Grafo multiagente compilado con checkpointer en memoria.")
    return compiled
