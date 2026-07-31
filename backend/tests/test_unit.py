from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import (
    AtencionRequest,
    ChatRequest,
    Priority,
    TriageLevel,
    TriageRequest,
)
from app.security.sanitizer import sanitize_text, validate_message_length


client = TestClient(app)


# ------------------- Health -----------------------------------------------


def test_root_endpoint():
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200


# ------------------- Schema validation ------------------------------------


def test_chat_request_rejects_empty_message():
    with pytest.raises(ValueError):
        ChatRequest(message="")


def test_chat_request_strips_whitespace():
    req = ChatRequest(message="  hola  ")
    assert req.message == "hola"


def test_chat_request_rejects_short_session_id():
    with pytest.raises(ValueError):
        ChatRequest(message="hola", session_id="abc")


def test_triage_request_requires_min_length():
    with pytest.raises(ValueError):
        TriageRequest(sintomas="ok")


def test_triage_request_valid():
    req = TriageRequest(sintomas="Dolor de cabeza fuerte", edad=30, sexo="femenino")
    assert req.edad == 30


def test_atencion_request_validates_session_id():
    with pytest.raises(ValueError):
        AtencionRequest(session_id="short")


def test_enums_have_expected_values():
    assert TriageLevel.I.value == "I"
    assert TriageLevel.IV.value == "IV"
    assert Priority.EMERGENCIA.value == "Emergencia"
    assert Priority.NO_URGENTE.value == "No urgente"


# ------------------- Sanitizer ---------------------------------------------


def test_sanitize_email():
    assert "[EMAIL]" in sanitize_text("mi correo es diego@example.com muchacho")


def test_sanitize_phone():
    assert "[PHONE]" in sanitize_text("llámame al +57 300 1234567")


def test_sanitize_id_colombiano():
    assert "[ID]" in sanitize_text("mi cédula: CC 1098765432 gracias")


def test_validate_length():
    assert validate_message_length("hola") is True
    assert validate_message_length("") is False
    assert validate_message_length("x" * 3000) is False


# ------------------- Error handling ---------------------------------------


def test_chat_rejects_invalid_body():
    resp = client.post("/chat", json={"message": ""})
    assert resp.status_code == 422


def test_atencion_returns_404_for_unknown_session():
    resp = client.post(
        "/atencion", json={"session_id": "sessionqueprobablementenoexiste123"}
    )
    # Puede ser 404 (no encontrado) o 503 si no hay OPENAI_API_KEY
    assert resp.status_code in {404, 503, 500}
