"""Endpoints REST de la aplicación."""
from app.api.atencion import router as atencion_router
from app.api.chat import router as chat_router
from app.api.triage import router as triage_router

__all__ = ["chat_router", "triage_router", "atencion_router"]
