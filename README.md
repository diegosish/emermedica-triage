# Emermédica — Asistente Inteligente de Triage

Prototipo de **auxiliar de enfermería digital** basado en IA Generativa, que
captura síntomas del paciente vía chat, realiza preguntas de seguimiento,
clasifica el nivel de triage (I–IV) y genera una **atención médica
estructurada** de apoyo a la decisión clínica.

> ⚠️ **Alcance no diagnóstico.** El sistema **no** emite diagnósticos
> médicos. Actúa únicamente como sistema de clasificación y apoyo. La
> valoración clínica definitiva corresponde a un profesional de la salud.

---

## Tabla de contenido

- [Arquitectura](#arquitectura)
- [Stack técnico](#stack-técnico)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Puesta en marcha rápida (Docker)](#puesta-en-marcha-rápida-docker)
- [Puesta en marcha manual](#puesta-en-marcha-manual)
- [APIs](#apis)
- [Casos de prueba](#casos-de-prueba)
- [Seguridad y cumplimiento](#seguridad-y-cumplimiento)
- [Observabilidad](#observabilidad)
- [Testing](#testing)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Limitaciones conocidas](#limitaciones-conocidas)

---

## Arquitectura

El backend orquesta una **arquitectura multiagente** con **LangGraph**.
Cada nodo del grafo tiene una responsabilidad clínica única:

```
                       ┌──────────────────────┐
   Paciente (chat) ──► │  symptom_extractor   │  Extrae síntomas
                       └──────────┬───────────┘  estructurados
                                  ▼
                       ┌──────────────────────┐
                       │  follow_up_decider   │  ¿Info suficiente?
                       └──────┬───────┬───────┘
                              │       │
                       ┌──────┘       └─────► END (pregunta al paciente)
                       ▼
                       ┌──────────────────────┐
                       │  triage_classifier   │  + RAG protocolos
                       └──────────┬───────────┘
                                  ▼
                       ┌──────────────────────┐
                       │ clinical_summarizer  │  Atención estructurada
                       └──────────┬───────────┘
                                  ▼
                                 END
```

- **Memoria conversacional** con `MemorySaver` de LangGraph, indexada por
  `session_id`. Cada turno del paciente rehidrata el estado y lo
  incrementa.
- **RAG** con FAISS + `text-embedding-3-small` sobre protocolos médicos
  en Markdown (Sistema de triage colombiano adaptado + Manchester).
- **Bypass determinístico de banderas rojas**: si el extractor identifica
  un signo de alarma vital (dolor torácico opresivo, disnea severa,
  déficit neurológico focal, etc.), el decisor de seguimiento se salta y
  el flujo pasa directo a clasificación. Esta regla dura protege contra
  alucinaciones del LLM en casos críticos.

Diagrama detallado en [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md).

---

## Stack técnico

| Capa            | Tecnología                                                |
|-----------------|-----------------------------------------------------------|
| Backend         | Python 3.11, FastAPI, Uvicorn, Pydantic v2                |
| Orquestación IA | LangGraph 0.2, LangChain 0.3                              |
| LLM             | OpenAI GPT-4o-mini (configurable a Claude / Gemini)       |
| RAG             | FAISS + `text-embedding-3-small`                          |
| Memoria         | `MemorySaver` de LangGraph (thread_id = session_id)       |
| Frontend        | React 18 + Vite 5 + Tailwind CSS 3                        |
| Contenedores    | Docker + docker-compose                                   |
| Observabilidad  | LangSmith (opcional) + auditoría JSONL local              |
| Tests           | Pytest (unit + integración)                               |

---

## Estructura del repositorio

```
emermedica-triage/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint
│   │   ├── config.py              # Settings desde .env
│   │   ├── schemas.py             # Contratos Pydantic
│   │   ├── agents/                # Multiagente LangGraph
│   │   │   ├── graph.py           # Compilación del grafo
│   │   │   ├── state.py           # Estado compartido
│   │   │   ├── llm_factory.py     # Factory del LLM
│   │   │   ├── symptom_agent.py
│   │   │   ├── follow_up_agent.py
│   │   │   ├── triage_agent.py
│   │   │   └── clinical_agent.py
│   │   ├── rag/
│   │   │   ├── retriever.py       # FAISS + embeddings
│   │   │   └── protocols/         # Documentos médicos (.md)
│   │   ├── api/                   # Endpoints /chat, /triage, /atencion
│   │   ├── security/
│   │   │   ├── audit.py           # Log JSONL con hashes
│   │   │   └── sanitizer.py       # Enmascarado de PII
│   │   └── prompts/               # System prompts por agente
│   ├── tests/
│   │   ├── test_cases.py          # Los 4 casos de la prueba
│   │   └── test_unit.py           # Unitarios sin LLM
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── pytest.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   ├── api/client.js
│   │   └── components/
│   │       ├── ChatInterface.jsx
│   │       ├── Message.jsx
│   │       ├── TriageBadge.jsx
│   │       └── AttentionCard.jsx
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   ├── nginx.conf
│   └── .env.example
├── docs/
│   ├── ARCHITECTURE.md
│   └── postman_collection.json
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Puesta en marcha rápida (Docker)

```bash
# 1. Clonar y entrar
git clone <repo-url> emermedica-triage
cd emermedica-triage

# 2. Configurar variables de entorno
cp backend/.env.example backend/.env
# Editar backend/.env y colocar tu OPENAI_API_KEY

# 3. Levantar todo
docker compose up --build
```

- Backend: <http://localhost:8000>  · Swagger en <http://localhost:8000/docs>
- Frontend: <http://localhost:5173>
- Health check: <http://localhost:8000/health>

---

## Puesta en marcha manual

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Editar .env → OPENAI_API_KEY=sk-...
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## APIs

Todos los endpoints devuelven JSON. Errores usan códigos HTTP estándar
(`422` validación, `404` no encontrado, `500` interno, `503` LLM no
disponible).

### `POST /chat` — Conversación turno a turno

```json
// Request
{
  "session_id": "opcional-si-es-el-primer-turno",
  "message": "Tengo un dolor fuerte en el pecho y no puedo respirar bien"
}

// Response (caso completo)
{
  "session_id": "a1b2c3d4e5f6...",
  "assistant_message": "Gracias por la información. Con base en lo que me cuentas, tu nivel de atención es Triage I (Emergencia)...",
  "needs_more_info": false,
  "is_complete": true,
  "turn": 1,
  "triage": {
    "triage": "I",
    "prioridad": "Emergencia",
    "especialidadSugerida": "Medicina de Urgencias",
    "justificacion": "Dolor torácico con disnea asociada...",
    "banderasRojas": ["dolor torácico", "dificultad respiratoria"],
    "protocolosConsultados": ["Dolor Torácico y Emergencias Cardiovasculares"]
  },
  "atencion": {
    "triage": "I",
    "prioridad": "Emergencia",
    "especialidadSugerida": "Medicina de Urgencias",
    "resumenClinico": "Paciente masculino de ... años que consulta por...",
    "sintomasReportados": ["dolor torácico", "dificultad respiratoria"],
    "banderasRojas": ["dolor torácico opresivo", "disnea"],
    "recomendacionesInmediatas": [
      "Acudir de inmediato a un servicio de urgencias.",
      "No conducir; llamar al 123 o solicitar traslado."
    ],
    "aclaracionLegal": "Este documento es generado por un sistema de apoyo..."
  }
}
```

### `POST /triage` — Clasificación standalone (sin conversación previa)

```json
// Request
{
  "sintomas": "Fiebre de 39°C desde hace 3 días",
  "edad": 45,
  "sexo": "masculino",
  "antecedentes": "Hipertensión controlada"
}

// Response
{
  "triage": "II",
  "prioridad": "Urgente",
  "especialidadSugerida": "Medicina General",
  "justificacion": "Fiebre alta sostenida por más de 48-72 horas en adulto...",
  "banderasRojas": [],
  "protocolosConsultados": ["Manejo de Fiebre en Adultos"]
}
```

### `POST /atencion` — Recupera la atención estructurada por sesión

```json
// Request
{ "session_id": "a1b2c3d4e5f6..." }

// Response (mismo shape que atencion en /chat)
```

Colección Postman lista para importar en
[`docs/postman_collection.json`](./docs/postman_collection.json).

---

## Casos de prueba

Los 4 casos requeridos por la especificación están cubiertos en
`backend/tests/test_cases.py`:

| Caso | Descripción                                          | Triage esperado |
|------|------------------------------------------------------|-----------------|
| 1    | Dolor fuerte en el pecho y dificultad para respirar  | I               |
| 2    | Fiebre de 39°C desde hace 3 días                     | II              |
| 3    | Tos y congestión nasal                               | III o IV        |
| 4    | Dolor leve de garganta                               | IV              |

Correr solamente los 4 casos:

```bash
cd backend
pytest tests/test_cases.py -m integration -v
```

---

## Seguridad y cumplimiento

- **Secretos por variables de entorno.** Ni la API key del LLM ni la de
  LangSmith se hardcodean. `.env` está en `.gitignore`.
- **Validación estricta de entradas** con Pydantic v2 (longitudes,
  rangos, session_id, edad 0-120).
- **Manejo de errores centralizado.** Handler global que evita fugas de
  stack trace al cliente y devuelve `500` con mensaje genérico.
- **Auditoría en JSONL** (`backend/logs/audit.log`). Cada evento guarda
  timestamp UTC, endpoint, session_id, hash SHA-256 truncado del input
  (nunca el texto plano) y metadatos no sensibles (nivel de triage,
  turno, especialidad).
- **Protección de PII**: sanitizer que enmascara correos, cédulas
  colombianas, teléfonos y tarjetas antes de cualquier log.
- **Alcance no diagnóstico** reforzado en cada system prompt de agente y
  en la respuesta final (`aclaracionLegal`).
- **CORS** restringido a orígenes explícitos vía variable de entorno
  `API_CORS_ORIGINS`.

---

## Observabilidad

- **Logging estructurado** por módulo con niveles configurables via
  `LOG_LEVEL`.
- **LangSmith (opcional)**: setear `LANGCHAIN_TRACING_V2=true` y
  `LANGCHAIN_API_KEY` habilita el trazado end-to-end de cada ejecución
  del grafo, útil para depurar prompts y latencia por agente.
- **Health check** en `/health` (usado por Docker).
- **Audit log** consumible para reportería de cumplimiento.

---

## Testing

```bash
cd backend

# Solo unitarios (sin costo, no requieren API key)
pytest tests/test_unit.py -v

# Los 4 casos requeridos (requieren OPENAI_API_KEY)
pytest tests/test_cases.py -m integration -v

# Cobertura completa
pytest --cov=app --cov-report=term-missing
```

---

## Decisiones de diseño

1. **Multiagente vs. agente único.** Se separó la lógica en 4 nodos
   especializados (extracción, decisión, clasificación, resumen) por dos
   razones: (a) permite intervenir cada paso independientemente
   (evaluación, tests, cambios de prompt) y (b) reduce el riesgo de
   alucinación al forzar salidas estructuradas en cada nodo.

2. **Regla determinística sobre LLM en banderas rojas.** El decisor de
   seguimiento tiene un bypass fuera-del-LLM: si el extractor detectó un
   signo de alarma vital, se salta la pregunta de seguimiento. En un
   sistema clínico, la seguridad debe ser determinística en los casos
   críticos; el LLM debe poder ser sobreescrito por reglas duras.

3. **RAG con protocolos versionados en Markdown.** Los documentos viven
   en el repo (`app/rag/protocols/`) para que sean revisables por
   equipo clínico, tengan control de versiones y no dependan de una
   base externa. En producción, migrar a un almacén centralizado
   (S3 + FAISS persistente o vector DB).

4. **Memoria por `session_id` con `MemorySaver`.** Para el prototipo,
   memoria en proceso es suficiente. Migración a Redis o PostgreSQL es
   directa cambiando el checkpointer sin tocar los agentes.

5. **Fallback defensivo.** Si el clasificador falla o devuelve un nivel
   inválido, se asigna Triage III (prioritario) como default seguro.
   Nunca se devuelve un IV automático.

6. **OpenAI por default, arquitectura agnóstica.** El `llm_factory`
   centraliza la creación del modelo. Cambiar a Claude o Gemini es
   modificar 5 líneas y una variable de entorno.

---

## Limitaciones conocidas

- **Los protocolos médicos incluidos son ilustrativos**, no oficiales.
  En un despliegue real, deben ser validados y firmados por el área
  médica de Emermédica.
- **La memoria conversacional es en proceso.** Si el backend reinicia,
  se pierden las sesiones activas. Migración a persistencia recomendada
  para producción.
- **No hay autenticación en los endpoints.** El prototipo asume un API
  gateway upstream. En producción: JWT o API keys por consumidor.
- **Sin rate limiting.** Recomendado agregar `slowapi` o rate limiting
  a nivel de gateway.
- **El costo por conversación** se optimiza con `gpt-4o-mini`. Para
  casos de mayor exactitud, subir a `gpt-4o` en el archivo `.env` con
  `LLM_MODEL=gpt-4o`.

---

## Autoría

Prototipo desarrollado como prueba técnica para Emermédica — Rol AI Dev.
