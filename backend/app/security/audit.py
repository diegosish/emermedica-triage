from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class AuditLogger:
    """Escribe eventos de auditoría en formato JSONL."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or get_settings().audit_log_file

    def log(
        self,
        event: str,
        session_id: Optional[str] = None,
        endpoint: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        input_text: Optional[str] = None,
    ) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "session_id": session_id,
            "endpoint": endpoint,
            "input_hash": _hash(input_text) if input_text else None,
            "metadata": metadata or {},
        }
        try:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as exc:  # noqa: BLE001
            logger.error("No se pudo escribir auditoría: %s", exc)


_audit_singleton: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    global _audit_singleton
    if _audit_singleton is None:
        _audit_singleton = AuditLogger()
    return _audit_singleton
