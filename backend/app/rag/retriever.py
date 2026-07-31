
from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import List

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings

logger = logging.getLogger(__name__)


def _load_protocol_documents(protocols_dir: Path) -> List[Document]:
    """Carga todos los .md como Documents con metadatos."""
    docs: List[Document] = []
    if not protocols_dir.exists():
        logger.warning("Directorio de protocolos no existe: %s", protocols_dir)
        return docs

    for md_file in sorted(protocols_dir.glob("*.md")):
        text = md_file.read_text(encoding="utf-8")
        # Título = primera línea con "# "
        title = md_file.stem
        for line in text.splitlines():
            if line.startswith("# "):
                title = line.lstrip("# ").strip()
                break
        docs.append(
            Document(
                page_content=text,
                metadata={"source": md_file.name, "title": title},
            )
        )
    logger.info("Cargados %d protocolos médicos", len(docs))
    return docs


def _split_documents(docs: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )
    return splitter.split_documents(docs)


@lru_cache(maxsize=1)
def get_vector_store() -> FAISS | None:
    """Construye (una vez) y devuelve el vector store de protocolos."""
    settings = get_settings()
    if not settings.openai_api_key:
        logger.warning(
            "OPENAI_API_KEY no configurada. El RAG estará deshabilitado."
        )
        return None

    docs = _load_protocol_documents(settings.protocols_dir)
    if not docs:
        return None

    chunks = _split_documents(docs)
    try:
        embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )
        vs = FAISS.from_documents(chunks, embeddings)
        logger.info("Vector store construido con %d chunks", len(chunks))
        return vs
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "No se pudo construir el vector store (¿API key inválida "
            "o sin acceso a red?): %s. El sistema seguirá operando "
            "sin RAG.",
            exc,
        )
        return None


class ProtocolRetriever:
    """Wrapper amigable para recuperar protocolos relevantes."""

    def __init__(self) -> None:
        self._vs = get_vector_store()
        self._top_k = get_settings().rag_top_k

    def is_available(self) -> bool:
        return self._vs is not None

    def retrieve(self, query: str) -> List[Document]:
        if not self._vs:
            return []
        try:
            return self._vs.similarity_search(query, k=self._top_k)
        except Exception as exc:  # noqa: BLE001
            logger.error("Error en retrieval RAG: %s", exc)
            return []

    def format_context(self, docs: List[Document]) -> str:
        """Formatea los documentos para inyectar en el prompt del LLM."""
        if not docs:
            return "No se recuperaron protocolos específicos para este caso."
        blocks = []
        for i, d in enumerate(docs, start=1):
            title = d.metadata.get("title", d.metadata.get("source", "Protocolo"))
            blocks.append(f"[Protocolo {i}: {title}]\n{d.page_content}")
        return "\n\n---\n\n".join(blocks)

    def titles(self, docs: List[Document]) -> List[str]:
        seen = []
        for d in docs:
            t = d.metadata.get("title", d.metadata.get("source", "Protocolo"))
            if t not in seen:
                seen.append(t)
        return seen
