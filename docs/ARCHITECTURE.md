# Arquitectura — Asistente Inteligente de Triage

Este documento detalla la arquitectura del sistema, las decisiones de
diseño y los flujos internos.

---

## 1. Vista de contexto

```
┌───────────────────────────────────────────────────────────────────┐
│                        Paciente (navegador)                       │
│                                                                   │
│                     Frontend React + Vite                         │
│                     (Chat conversacional)                         │
└──────────────────────────────┬────────────────────────────────────┘
                               │  HTTPS / JSON
                               ▼
┌───────────────────────────────────────────────────────────────────┐
│                    FastAPI (Backend Python)                       │
│                                                                   │
│   POST /chat  ─────►  ┌──────────────────────────┐                │
│   POST /triage ────►  │  Orquestador LangGraph   │                │
│   POST /atencion ──►  │  (4 agentes + memoria)   │                │
│                       └────────────┬─────────────┘                │
│                                    │                              │
│           ┌────────────────────────┴────────────────────────┐     │
│           ▼                     ▼                    ▼      │     │
│   ┌───────────────┐   ┌──────────────────┐   ┌────────────┐ │     │
│   │   FAISS VS    │   │  MemorySaver     │   │  Audit Log │ │     │
│   │ (protocolos)  │   │ (thread_id=sess) │   │   (JSONL)  │ │     │
│   └───────┬───────┘   └──────────────────┘   └────────────┘ │     │
│           │                                                 │     │
└───────────┼─────────────────────────────────────────────────┼─────┘
            │                                                 │
            ▼                                                 ▼
   ┌────────────────┐                             ┌──────────────────┐
   │  OpenAI API    │                             │  LangSmith       │
   │ - LLM chat     │                             │  (opcional)      │
   │ - Embeddings   │                             │  Tracing         │
   └────────────────┘                             └──────────────────┘
```

---

## 2. Vista de componentes internos (backend)

```
app/
├── main.py                  ── FastAPI + CORS + lifespan + exception handler
│
├── api/                     ── Capa de transporte
│   ├── chat.py              ── Endpoint /chat
│   ├── triage.py            ── Endpoint /triage
│   ├── atencion.py          ── Endpoint /atencion
│   └── graph_service.py     ── Adaptador entre HTTP y grafo
│
├── agents/                  ── Capa de dominio (multiagente)
│   ├── graph.py             ── Compilación del grafo LangGraph
│   ├── state.py             ── TypedDict compartido
│   ├── llm_factory.py       ── Creación abstracta del LLM
│   ├── symptom_agent.py     ── Nodo 1: extracción sintomática
│   ├── follow_up_agent.py   ── Nodo 2: decisión de seguimiento
│   ├── triage_agent.py      ── Nodo 3: clasificación (con RAG)
│   └── clinical_agent.py    ── Nodo 4: resumen clínico
│
├── rag/                     ── Retrieval-Augmented Generation
│   ├── retriever.py         ── FAISS + embeddings
│   └── protocols/*.md       ── Corpus de protocolos médicos
│
├── prompts/                 ── System prompts por agente
│   └── system_prompts.py
│
├── security/                ── Seguridad transversal
│   ├── audit.py             ── Auditoría JSONL con hashes
│   └── sanitizer.py         ── Enmascarado de PII
│
├── memory/                  ── Placeholder para futura persistencia
│   └── __init__.py
│
├── schemas.py               ── Contratos Pydantic v2
└── config.py                ── Settings via pydantic-settings
```

---

## 3. Grafo multiagente detallado

```
                                START
                                  │
                                  ▼
                    ┌─────────────────────────┐
                    │  symptom_extractor      │
                    │  (LLM + JSON parsing)   │
                    │                         │
                    │  Extrae:                │
                    │  - sintomas: List[str]  │
                    │  - duracion             │
                    │  - intensidad           │
                    │  - edad, sexo           │
                    │  - antecedentes         │
                    │  - detected_red_flags   │
                    └───────────┬─────────────┘
                                │
                                ▼
                    ┌─────────────────────────┐
                    │  follow_up_decider      │
                    │                         │
                    │  Reglas duras primero:  │
                    │  · red_flags → skip     │
                    │  · turn ≥ 3 → skip      │
                    │                         │
                    │  Si no, LLM decide.     │
                    └────┬───────────────┬────┘
                         │               │
              needs_more_info?           │
                   TRUE                  │  FALSE
                    │                    │
                    ▼                    ▼
                   END           ┌─────────────────────────┐
              (pregunta al       │  triage_classifier      │
               paciente)         │                         │
                                 │  1. Retrieval FAISS     │
                                 │     con síntomas +      │
                                 │     red_flags como      │
                                 │     query.              │
                                 │  2. Contexto + caso →   │
                                 │     LLM.                │
                                 │  3. Valida nivel I-IV.  │
                                 │  4. Fallback Triage III │
                                 │     si el nivel es      │
                                 │     inválido.           │
                                 └───────────┬─────────────┘
                                             │
                                             ▼
                                 ┌─────────────────────────┐
                                 │  clinical_summarizer    │
                                 │                         │
                                 │  Genera:                │
                                 │  - resumenClinico       │
                                 │  - sintomasReportados   │
                                 │  - banderasRojas        │
                                 │  - recomendaciones      │
                                 └───────────┬─────────────┘
                                             │
                                             ▼
                                            END
```

### Decisión: ¿por qué reglas determinísticas encima del LLM?

En un sistema de apoyo clínico, cuando un paciente reporta un signo de
alarma vital (dolor torácico opresivo, disnea severa, alteración de
conciencia), **no se puede confiar en que un LLM correctamente detecte
la urgencia el 100% de las veces**. La estrategia adoptada:

1. Un extractor identifica el signo de alarma en texto libre.
2. Una regla dura (`if detected_red_flags: skip_follow_up`) fuerza el
   flujo a clasificación.
3. El clasificador, con RAG de protocolos, asigna Triage I o II con
   justificación explícita.

Esta separación permite auditar cada paso y da al equipo clínico la
posibilidad de ajustar la lista de "banderas rojas duras" sin tocar
los prompts.

---

## 4. Ciclo de vida de un turno de conversación

```
Cliente HTTP           FastAPI            LangGraph           OpenAI
    │                    │                   │                  │
    │ POST /chat         │                   │                  │
    │───────────────────►│                   │                  │
    │  {session, msg}    │                   │                  │
    │                    │                   │                  │
    │                    │ get_state(sess)   │                  │
    │                    │──────────────────►│                  │
    │                    │◄──────────────────│                  │
    │                    │ prev_state        │                  │
    │                    │                   │                  │
    │                    │ invoke(msg)       │                  │
    │                    │──────────────────►│                  │
    │                    │                   │                  │
    │                    │       ┌───────────┤  symptom_extract │
    │                    │       │           │─────────────────►│
    │                    │       │           │◄─────────────────│
    │                    │       │           │  JSON structured │
    │                    │       ▼           │                  │
    │                    │  follow_up_dec    │─────────────────►│
    │                    │       │           │◄─────────────────│
    │                    │  needs_info?      │                  │
    │                    │   ─── yes ──► END │                  │
    │                    │   ─── no          │                  │
    │                    │       ▼           │                  │
    │                    │  triage_class +   │─── retrieval ───►│
    │                    │      RAG          │◄─── embeddings ──│
    │                    │       │           │─── chat ────────►│
    │                    │       │           │◄─── level ───────│
    │                    │       ▼           │                  │
    │                    │  clinical_sum     │─────────────────►│
    │                    │                   │◄─────────────────│
    │                    │                   │                  │
    │                    │◄──────────────────│                  │
    │                    │  final_state      │                  │
    │                    │                   │                  │
    │                    │ audit.log()       │                  │
    │                    │                   │                  │
    │◄───────────────────│                   │                  │
    │  ChatResponse      │                   │                  │
```

---

## 5. Modelo de datos (estado del grafo)

```python
class TriageState(TypedDict, total=False):
    # Conversación (add_messages: acumulativo)
    messages: List[BaseMessage]
    session_id: str
    turn_count: int

    # Extracción sintomática
    symptoms: List[str]
    duration: str | None
    intensity: str | None       # leve | moderada | severa
    age: int | None
    sex: str | None
    antecedents: str | None
    detected_red_flags: List[str]

    # Decisión de seguimiento
    needs_follow_up: bool
    follow_up_question: str
    follow_up_reason: str

    # Clasificación
    triage_level: str            # I | II | III | IV
    priority: str                # Emergencia | Urgente | Prioritario | No urgente
    suggested_specialty: str
    triage_justification: str
    triage_red_flags: List[str]
    protocols_consulted: List[str]

    # Atención estructurada final
    clinical_summary: str
    reported_symptoms: List[str]
    immediate_recommendations: List[str]

    # Control de flujo
    stage: str                   # capture | follow_up | classify | done
```

---

## 6. Flujo RAG

```
Query = síntomas + red_flags + intensidad + duración
                │
                ▼
    ┌───────────────────────────┐
    │  OpenAIEmbeddings         │
    │  text-embedding-3-small   │
    └───────────┬───────────────┘
                ▼
    ┌───────────────────────────┐
    │  FAISS similarity_search  │
    │  k=3 (configurable)       │
    └───────────┬───────────────┘
                ▼
    Top-3 chunks de protocolos
                │
                ▼
    Formato como contexto en el prompt del
    clasificador de triage con títulos de
    protocolo y contenido relevante.
```

### Documentos incluidos

| Archivo                                | Cubre                                       |
|----------------------------------------|---------------------------------------------|
| `01_sistema_triage_general.md`         | Niveles I-IV, banderas rojas globales       |
| `02_dolor_toracico_cardiovascular.md`  | Emergencias cardíacas                       |
| `03_fiebre_e_infeccion.md`             | Umbrales de fiebre en adultos               |
| `04_sintomas_respiratorios_altos.md`   | Tos, congestión, odinofagia                 |
| `05_banderas_rojas_neurologicas.md`    | ACV, cefaleas, convulsiones                 |

Los documentos son ilustrativos y adaptables. En producción deben ser
validados por el área médica.

---

## 7. Seguridad — capas defensivas

```
┌──────────────────────────────────────────────────────────────┐
│  1. Validación de entrada (Pydantic)                         │
│     - min_length, max_length en cada campo                   │
│     - Regex y range validators                               │
├──────────────────────────────────────────────────────────────┤
│  2. Sanitización de PII antes de logs                        │
│     - Email, teléfono, cédula CO, tarjetas → enmascarados    │
├──────────────────────────────────────────────────────────────┤
│  3. Manejo centralizado de excepciones                       │
│     - Handler global que no expone stack traces              │
│     - Códigos HTTP semánticos (422, 404, 500, 503)           │
├──────────────────────────────────────────────────────────────┤
│  4. Auditoría (JSONL)                                        │
│     - Cada evento con timestamp UTC, endpoint, session_id    │
│     - Input SOLO como hash SHA-256 truncado                  │
├──────────────────────────────────────────────────────────────┤
│  5. Secretos por variables de entorno                        │
│     - .env en .gitignore                                     │
│     - Pydantic Settings valida su presencia                  │
├──────────────────────────────────────────────────────────────┤
│  6. CORS restringido                                         │
│     - Solo orígenes explícitos vía API_CORS_ORIGINS          │
├──────────────────────────────────────────────────────────────┤
│  7. Reforzamiento en prompts                                 │
│     - Disclaimer "no diagnóstico" en cada system prompt      │
│     - Aclaración legal en la respuesta final                 │
└──────────────────────────────────────────────────────────────┘
```

---

## 8. Extensiones futuras

- **Persistencia de sesiones** con Redis o PostgreSQL como
  checkpointer alternativo. LangGraph tiene `RedisSaver` y
  `PostgresSaver` de primera clase.
- **Autenticación** vía JWT o mTLS entre gateway y backend.
- **Rate limiting** con `slowapi` o `fastapi-limiter`.
- **Guardrails semánticos adicionales** (por ejemplo, LlamaGuard o
  reglas de contenido) antes de responder al paciente.
- **Fine-tuning ligero** del clasificador con casos históricos de
  Emermédica para reducir dependencia del RAG en casos comunes.
- **Multicanal**: integración con WhatsApp Business API vía adapter
  encima del endpoint `/chat`.
- **Panel de observabilidad** para el equipo médico con métricas de
  distribución de niveles de triage y tiempos de decisión.
