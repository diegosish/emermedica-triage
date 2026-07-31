from __future__ import annotations

import os
from typing import Dict

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def _classify(client: TestClient, sintomas: str, **extra) -> Dict:
    resp = client.post("/triage", json={"sintomas": sintomas, **extra})
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="Requiere OPENAI_API_KEY",
)
class TestCasosPrueba:
    """Los 4 casos de la especificación técnica."""

    def test_caso_1_dolor_toracico_disnea(self, client):
        """Caso 1: Dolor fuerte en el pecho y dificultad para respirar → Triage I."""
        result = _classify(
            client,
            "Dolor fuerte en el pecho y dificultad para respirar",
            edad=45,
            sexo="masculino",
        )
        assert result["triage"] == "I"
        assert result["prioridad"] == "Emergencia"

    def test_caso_2_fiebre_alta_tres_dias(self, client):
        """Caso 2: Fiebre de 39°C hace 3 días → Triage II."""
        result = _classify(
            client,
            "Fiebre de 39 grados desde hace 3 días",
            edad=35,
        )
        assert result["triage"] == "II"
        assert result["prioridad"] == "Urgente"

    def test_caso_3_tos_congestion_nasal(self, client):
        """Caso 3: Tos y congestión nasal → Triage III o IV."""
        result = _classify(
            client,
            "Tengo tos y congestión nasal desde hace dos días, sin fiebre",
            edad=28,
        )
        assert result["triage"] in {"III", "IV"}

    def test_caso_4_dolor_leve_garganta(self, client):
        """Caso 4: Dolor leve de garganta → Triage IV."""
        result = _classify(
            client,
            "Tengo un dolor muy leve en la garganta desde ayer, sin fiebre",
            edad=30,
        )
        assert result["triage"] == "IV"
        assert result["prioridad"] == "No urgente"
