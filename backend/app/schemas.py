from __future__ import annotations

from enum import Enum
from typing import List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


# ----------------------------- Enums -----------------------------------------


class TriageLevel(str, Enum):
    I = "I"
    II = "II"
    III = "III"
    IV = "IV"


class Priority(str, Enum):
    EMERGENCIA = "Emergencia"
    URGENTE = "Urgente"
    PRIORITARIO = "Prioritario"
    NO_URGENTE = "No urgente"


# ----------------------------- Chat ------------------------------------------


class ChatRequest(BaseModel):
    """Turno de conversación desde el paciente."""

    session_id: Optional[str] = Field(
        default=None,
        description="Identificador de sesión. Si es None, se crea uno nuevo.",
    )
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El mensaje no puede estar vacío.")
        return v

    @field_validator("session_id")
    @classmethod
    def _validate_session(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and (len(v) < 8 or len(v) > 64):
            raise ValueError("session_id debe tener entre 8 y 64 caracteres.")
        return v


class ChatResponse(BaseModel):
    session_id: str
    assistant_message: str
    needs_more_info: bool = Field(
        ..., description="True si el asistente necesita más datos del paciente."
    )
    is_complete: bool = Field(
        ..., description="True cuando el triage y la atención ya se pueden emitir."
    )
    triage: Optional["TriageResult"] = None
    atencion: Optional["AtencionMedica"] = None
    turn: int


# ----------------------------- Triage ----------------------------------------


class TriageRequest(BaseModel):
    """Clasificación de triage a partir de una descripción sintomática."""

    sintomas: str = Field(..., min_length=3, max_length=4000)
    edad: Optional[int] = Field(default=None, ge=0, le=120)
    sexo: Optional[Literal["masculino", "femenino", "otro"]] = None
    antecedentes: Optional[str] = Field(default=None, max_length=2000)


class TriageResult(BaseModel):
    triage: TriageLevel
    prioridad: Priority
    especialidadSugerida: str
    justificacion: str = Field(
        ..., description="Racional clínico basado en protocolos recuperados."
    )
    banderasRojas: List[str] = Field(default_factory=list)
    protocolosConsultados: List[str] = Field(default_factory=list)


# ----------------------------- Atención Médica -------------------------------


class AtencionRequest(BaseModel):
    session_id: str = Field(..., min_length=8, max_length=64)


class AtencionMedica(BaseModel):
    """Atención médica estructurada (auxiliar, NO diagnóstica)."""

    triage: TriageLevel
    prioridad: Priority
    especialidadSugerida: str
    resumenClinico: str
    sintomasReportados: List[str]
    banderasRojas: List[str] = Field(default_factory=list)
    recomendacionesInmediatas: List[str] = Field(default_factory=list)
    aclaracionLegal: str = (
        "Este documento es generado por un sistema de apoyo a la toma de "
        "decisiones. NO constituye diagnóstico médico. La valoración clínica "
        "definitiva corresponde a un profesional de la salud."
    )


# ----------------------------- Errors ----------------------------------------


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    request_id: str = Field(default_factory=lambda: str(uuid4()))


ChatResponse.model_rebuild()
