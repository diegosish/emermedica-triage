from __future__ import annotations

import re
from typing import Final

_EMAIL: Final = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
_PHONE: Final = re.compile(r"\+?\d[\d\s\-\.\(\)]{6,}\d")
_ID_CO: Final = re.compile(r"\b(CC|TI|CE|Cédula|Cedula)\s*[:#]?\s*\d{6,12}\b", re.IGNORECASE)
_CARD: Final = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def sanitize_text(text: str) -> str:
    """Enmascara PII. Orden: primero patrones específicos con prefijo
    (email, cédula CO, tarjeta) y por último el genérico de teléfono."""
    if not text:
        return text
    text = _EMAIL.sub("[EMAIL]", text)
    text = _ID_CO.sub("[ID]", text)
    text = _CARD.sub("[CARD]", text)
    text = _PHONE.sub("[PHONE]", text)
    return text


def validate_message_length(text: str, max_len: int = 2000) -> bool:
    return 1 <= len(text.strip()) <= max_len
