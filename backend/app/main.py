from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import atencion_router, chat_router, triage_router
from app.config import get_settings
from app.rag import get_vector_store

# Configuración de logging temprana ------------------------------------------
_settings = get_settings()
logging.basicConfig(
    level=getattr(logging, _settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("emermedica.main")

# LangSmith (opcional) ------------------------------------------------------
if _settings.langchain_tracing_v2 and _settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = _settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = _settings.langchain_project
    logger.info("Tracing LangSmith habilitado (proyecto=%s)", _settings.langchain_project)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Precarga el vector store al iniciar."""
    logger.info("Precargando vector store de protocolos...")
    try:
        vs = get_vector_store()
        if vs is None:
            logger.warning(
                "Vector store no disponible. Verifica OPENAI_API_KEY y "
                "protocolos en %s.",
                _settings.protocols_dir,
            )
        else:
            logger.info("Vector store listo.")
    except Exception as exc:  # noqa: BLE001
        logger.error("Fallo al precargar RAG: %s", exc)
    yield
    logger.info("Shutdown limpio.")


app = FastAPI(
    title="Emermédica - Asistente Inteligente de Triage",
    description=(
        "Prototipo de asistente auxiliar de enfermería digital. "
        "Este servicio NO emite diagnósticos médicos. Su función es "
        "capturar síntomas, hacer preguntas de seguimiento, clasificar "
        "el nivel de triage y generar una atención estructurada de apoyo."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS ----------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Manejador global de excepciones -------------------------------------------
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Excepción no controlada en %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "detail": "Ha ocurrido un error inesperado.",
        },
    )


# Endpoints -----------------------------------------------------------------
@app.get("/", tags=["health"])
async def root():
    return {
        "service": "Emermédica Triage",
        "status": "ok",
        "version": app.version,
    }


@app.get("/health", tags=["health"])
async def health():
    settings = get_settings()
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "rag_enabled": get_vector_store() is not None,
    }


app.include_router(chat_router)
app.include_router(triage_router)
app.include_router(atencion_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=_settings.api_host,
        port=_settings.api_port,
        reload=False,
    )
