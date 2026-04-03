# BA Agent — AI-Powered Business Analyst

> A full-stack agentic web application that replaces and augments the Business Analyst role.
> Built with **Claude AI** (multi-agent), **FastAPI**, **React**, and **PostgreSQL** — deployed via Docker.

---

## What It Does

BA Agent replaces the traditional Business Analyst workflow through a conversational AI interface. You describe what you need, and the right specialist agent handles it automatically — no prompt engineering required.

| Tell the agent... | It does... |
|---|---|
| "Elicit requirements for a patient booking system" | Runs a structured interview, extracts actors/goals/constraints |
| "Generate a BRD for this project" | Produces a full Business Requirements Document (DOCX + PDF) |
| "Decompose the auth feature into epics and stories" | Breaks it down with acceptance criteria and story points |
| "Map the customer onboarding workflow" | Renders a Mermaid swimlane/flowchart inline in chat |
| "Analyse the uploaded sales data" | Reads CSV/Excel, generates charts, surfaces KPIs |
| "Push the stories to JIRA" | Creates epics/stories in JIRA Cloud via REST API |
| "What does the policy PDF say about data retention?" | RAG search over uploaded domain documents |
| "What code is impacted if we add MFA?" | Clones the git repo and produces an impact matrix |

---

## Architecture

See [architecture.html](architecture.html) for the full interactive diagram.

```
Browser (React + TypeScript)
        │  SSE streaming  │  REST
        ▼                 ▼
   nginx (/api proxy)
        │
        ▼
FastAPI Backend (Python 3.12)
        │
        ▼
Orchestrator Agent  ──── Intent Classifier (keyword regex, zero LLM calls)
        │
        ├── Requirements Agent    (Claude Sonnet 4.6)
        ├── Document Agent        (Claude Sonnet 4.6)  → DOCX + PDF export
        ├── Epic/Story Agent      (Claude Sonnet 4.6)
        ├── Process Agent         (Claude Sonnet 4.6)  → Mermaid diagrams
        ├── Data Agent            (Claude Sonnet 4.6)  → Recharts JSON
        ├── JIRA Agent            (Claude Haiku 4.5)   → JIRA REST API v3
        ├── Knowledge Agent       (Claude Sonnet 4.6)  → ChromaDB RAG
        └── Impact Agent          (Claude Opus 4.6)    → Git repo analysis
                │
                ├── PostgreSQL    (projects, messages, documents, requirements)
                ├── ChromaDB      (domain knowledge embeddings)
                └── File System   (uploads, repos, generated docs)
```

---

## Features

| Capability | Agent | Phase |
|---|---|---|
| Conversational Requirements Elicitation | Requirements Agent | ✅ 1 |
| BRD / FRD / PRD / User Story / User Guide Generation | Document Agent | ✅ 2 |
| Epic → Story → Sub-Task Decomposition | Epic/Story Agent | ✅ 2 |
| DOCX & PDF Export | Document Tools | ✅ 2 |
| Process Mapping — Mermaid BPMN / Flowcharts / Swimlanes | Process Agent | ✅ 3 |
| Data Analysis — CSV/Excel upload, charts, KPI insights | Data Agent | ✅ 3 |
| File Upload (CSV, Excel, PDF, DOCX, TXT) | Upload API | ✅ 3 |
| JIRA / Azure DevOps / Linear Integration (bidirectional) | JIRA Agent | ✅ 4 |
| Domain Knowledge RAG (ChromaDB) | Knowledge Agent | ✅ 5 |
| Code Impact Analysis (git repo analysis) | Impact Agent | ✅ 5 |
| Rate limiting, Audit logs, pytest suite, Production Docker | Platform | ✅ 6 |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12 + FastAPI (async) |
| AI / Agents | Anthropic Claude API — Opus 4.6 / Sonnet 4.6 / Haiku 4.5 |
| Streaming | Server-Sent Events (SSE) via sse-starlette |
| Database | PostgreSQL 16 + SQLAlchemy async + asyncpg |
| Auth | JWT (python-jose + passlib bcrypt) |
| Frontend | React 18 + TypeScript + Tailwind CSS + Vite |
| Process Diagrams | Mermaid.js (rendered inline in chat) |
| Data Charts | Recharts — Bar, Line, Pie (rendered inline in chat) |
| Document Export | python-docx (DOCX) + fpdf2 (PDF) |
| Data Analysis | pandas + openpyxl |
| JIRA Integration | JIRA REST API v3 via httpx |
| Vector Store | ChromaDB (persistent local) |
| Document Parsing | pypdf + python-docx |
| Git Analysis | GitPython + subprocess |
| Rate Limiting | slowapi (per-IP, per-route) |
| Testing | pytest + pytest-asyncio + httpx (in-memory SQLite) |
| Containerization | Docker multi-stage builds + nginx + Docker Compose |

---

## Project Structure

```
ba-agent/
├── backend/
│   ├── main.py                        # FastAPI app — middleware, routers, error handler
│   ├── config.py                      # Pydantic settings — env vars, rate limits
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── Dockerfile                     # Multi-stage: builder → runtime (non-root user)
│   ├── db/
│   │   ├── database.py                # Async SQLAlchemy engine + session factory
│   │   ├── models.py                  # User, Project, Message, Requirement, Document,
│   │   │                             #   UploadedFile, JiraConfig, KnowledgeDoc,
│   │   │                             #   CodeRepo, AuditLog
│   │   └── audit.py                   # log_action() helper
│   ├── agents/
│   │   ├── orchestrator.py            # Intent router + RAG injection for general answers
│   │   ├── intent_classifier.py       # Keyword regex — 9 intents, zero LLM calls
│   │   ├── requirements_agent.py      # Structured elicitation interview (Sonnet 4.6)
│   │   ├── document_agent.py          # BRD / FRD / PRD / User Story / User Guide (Sonnet 4.6)
│   │   ├── epic_story_agent.py        # Epic → Story → Sub-task decomposition (Sonnet 4.6)
│   │   ├── process_agent.py           # Mermaid BPMN / flowchart / sequence (Sonnet 4.6)
│   │   ├── data_agent.py              # CSV/Excel analysis + chart JSON (Sonnet 4.6)
│   │   ├── jira_agent.py              # JIRA push/pull/query (Haiku 4.5)
│   │   ├── knowledge_agent.py         # Domain knowledge RAG (Sonnet 4.6)
│   │   └── impact_agent.py            # Code impact analysis (Opus 4.6)
│   ├── api/
│   │   ├── auth.py                    # Register / Login / /me
│   │   ├── chat.py                    # POST /chat — SSE stream, auto-save docs, audit
│   │   ├── projects.py                # Project CRUD
│   │   ├── documents.py               # List / view / download DOCX & PDF / delete
│   │   ├── requirements_api.py        # Requirements CRUD + versioning
│   │   ├── upload.py                  # File upload → auto-embed into ChromaDB
│   │   ├── integrations.py            # JIRA configure / push / pull / sprint / chat
│   │   ├── code_repo.py               # Repo connect/sync, knowledge stats
│   │   └── audit.py                   # GET /audit — paginated audit trail
│   ├── tools/
│   │   ├── document_tools.py          # DOCX + PDF generation from markdown
│   │   ├── data_tools.py              # pandas CSV/Excel summariser
│   │   ├── jira_tools.py              # JiraClient — JIRA REST API v3
│   │   ├── knowledge_tools.py         # ChromaDB embed + retrieve
│   │   └── code_tools.py              # Git clone, file tree, grep, file read
│   └── tests/
│       ├── conftest.py                # SQLite fixtures, client, auth_client
│       ├── test_auth.py
│       ├── test_projects.py
│       ├── test_requirements.py
│       ├── test_intent_classifier.py
│       ├── test_document_tools.py
│       ├── test_knowledge_tools.py
│       └── test_audit.py
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.tsx / Register.tsx
│   │   │   ├── Home.tsx               # Project list
│   │   │   └── Project.tsx            # Main BA workspace
│   │   ├── components/
│   │   │   ├── Chat/                  # SSE chat — Mermaid, charts, JIRA tables inline
│   │   │   ├── Sidebar/               # Documents, uploads, JIRA, Knowledge, Repo panels
│   │   │   ├── DocumentViewer/        # Modal viewer with DOCX/PDF download
│   │   │   ├── ProcessDiagram/        # MermaidRenderer — zoom + SVG download
│   │   │   ├── DataDashboard/         # ChartRenderer — Bar, Line, Pie (Recharts)
│   │   │   ├── Integrations/          # JiraPanel — connect, configure, status
│   │   │   └── Knowledge/             # KnowledgePanel + RepoPanel
│   │   └── api/                       # Auth context + typed API client
│   ├── Dockerfile                     # Multi-stage: node builder → nginx runtime
│   ├── Dockerfile.dev                 # Dev: Vite hot-reload
│   ├── nginx.conf                     # /api proxy, SSE config, SPA fallback
│   └── package.json
├── docker-compose.yml                 # Production — named volumes, health checks
├── docker-compose.dev.yml             # Dev override — hot reload, port 5173
├── .env.example
├── architecture.html                  # Interactive architecture diagram
└── README.md
```

---

## Getting Started

### Prerequisites

- Docker + Docker Compose (recommended), **or**
- Python 3.12+ + Node.js 20+ + PostgreSQL 16+
- Anthropic API key → [console.anthropic.com](https://console.anthropic.com)

---

### Option A — Docker (Production)

```bash
git clone <repo-url>
cd ba-agent
cp .env.example .env
```

Edit `.env` — minimum required:
```env
ANTHROPIC_API_KEY=sk-ant-api03-...
JWT_SECRET=your-32-char-random-secret
POSTGRES_PASSWORD=your-db-password
```

```bash
docker-compose up --build -d
```

| Service | URL |
|---|---|
| Frontend | http://localhost |
| Backend API | http://localhost/api |
| API Docs (Swagger) | http://localhost/api/docs |

---

### Option B — Docker (Development, hot-reload)

```bash
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

### Option C — Local (no Docker)

#### 1. Environment variables

```bash
cp .env.example .env
```

Edit `.env` — minimum required:

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic API key from [console.anthropic.com](https://console.anthropic.com) |
| `DATABASE_URL` | PostgreSQL async URL (default: `postgresql+asyncpg://postgres:postgres@localhost:5432/ba_agent`) |
| `JWT_SECRET` | A long random string for signing JWT tokens |

Optional JIRA variables (`JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY`) can be left blank — JIRA is configured per-project in the UI.

#### 2. Create the PostgreSQL database

```bash
psql -U postgres -c "CREATE DATABASE ba_agent;"
```

#### 3. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API runs at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

> Database tables are created automatically on first startup via SQLAlchemy's `create_all`.

#### 4. Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The UI runs at `http://localhost:5173`.

#### 5. Open the app

Navigate to `http://localhost:5173`, click **Register** to create an account, then **Login**.

---

## Intent Routing

The Orchestrator classifies the user's message using **keyword regex patterns** — no extra LLM call, no latency overhead.

| Trigger words / phrases | Agent dispatched | Model |
|---|---|---|
| "generate BRD / FRD / PRD" | Document Agent | Sonnet 4.6 |
| "create user stories / user guide" | Document Agent | Sonnet 4.6 |
| "elicit / gather requirements" | Requirements Agent | Sonnet 4.6 |
| "decompose / epic / sprint backlog" | Epic/Story Agent | Sonnet 4.6 |
| "flowchart / swimlane / bpmn / process map" | Process Agent | Sonnet 4.6 |
| "analyse data / chart / trend / KPI" | Data Agent | Sonnet 4.6 |
| "jira / azure devops / push ticket / sprint" | JIRA Agent | Haiku 4.5 |
| "domain knowledge / uploaded doc / from PDF" | Knowledge Agent | Sonnet 4.6 |
| "code impact / affected files / repo" | Impact Agent | Opus 4.6 |
| Everything else | Orchestrator (general) | Opus 4.6 |

---

## JIRA / ALM Integration

### Connect
1. Open a project → **sidebar → JIRA / ALM**
2. Enter: JIRA Cloud URL, email, API token, project key
3. Click **Connect & Test** — verified instantly

> Get your API token: https://id.atlassian.com/manage-profile/security/api-tokens

### Use via chat

```
"Push the epics and stories to JIRA"
"Show me the current sprint"
"What's in the backlog?"
"Create a ticket for the login bug"
```

### Push flow
1. Agent parses the conversation for epics/stories
2. Outputs a `jira-push` JSON block
3. Backend auto-executes against the JIRA API
4. Returns a summary table of created issue keys

---

## Domain Knowledge RAG

1. Upload a PDF, DOCX, or TXT in the **sidebar → Uploaded Files**
2. File is automatically chunked and embedded into **ChromaDB**
3. Ask questions in chat — the Knowledge Agent retrieves relevant chunks and grounds its answer

```
"What does the uploaded policy say about data retention?"
"Find any mention of SLA in the knowledge base"
"Summarise the requirements spec I uploaded"
```

The **Knowledge Panel** in the sidebar shows how many chunks are embedded per document.

---

## Code Impact Analysis

1. Connect a git repo in **sidebar → Code Repository** (paste a GitHub/GitLab URL)
2. The backend clones it with `git clone --depth 1`
3. Ask impact questions in chat

```
"What code files are impacted if we add MFA to the login flow?"
"Which modules need to change for the new payment gateway?"
"Analyse the impact of removing the legacy API endpoint"
```

The Impact Agent (Claude Opus 4.6) walks the file tree, greps for relevant patterns, and produces a **Impact Matrix** table with risk levels and suggested owners.

---

## API Reference

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Login → JWT token |
| GET | `/auth/me` | Current user |

### Projects
| Method | Endpoint | Description |
|---|---|---|
| GET | `/projects` | List projects |
| POST | `/projects` | Create project |
| GET | `/projects/{id}` | Get project |
| PUT | `/projects/{id}` | Update project |
| DELETE | `/projects/{id}` | Delete project |

### Chat
| Method | Endpoint | Description |
|---|---|---|
| POST | `/chat` | Send message (SSE stream) |
| GET | `/chat/{project_id}/history` | Chat history |

### Documents
| Method | Endpoint | Description |
|---|---|---|
| GET | `/documents/{project_id}` | List documents |
| GET | `/documents/{project_id}/{doc_id}` | Get content |
| GET | `/documents/{project_id}/{doc_id}/download/pdf` | Download PDF |
| GET | `/documents/{project_id}/{doc_id}/download/docx` | Download DOCX |
| DELETE | `/documents/{project_id}/{doc_id}` | Delete |

### Requirements
| Method | Endpoint | Description |
|---|---|---|
| GET | `/requirements/{project_id}` | List requirements |
| POST | `/requirements/{project_id}` | Create |
| PUT | `/requirements/{project_id}/{req_id}` | Update |
| DELETE | `/requirements/{project_id}/{req_id}` | Delete |

### Uploads
| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload/{project_id}` | Upload file (auto-embeds docs) |
| GET | `/upload/{project_id}` | List uploads |
| DELETE | `/upload/{project_id}/{upload_id}` | Delete |

### JIRA / ALM
| Method | Endpoint | Description |
|---|---|---|
| POST | `/integrations/{project_id}/jira` | Configure |
| GET | `/integrations/{project_id}/jira` | Get config |
| DELETE | `/integrations/{project_id}/jira` | Disconnect |
| POST | `/integrations/{project_id}/jira/push` | Push items |
| GET | `/integrations/{project_id}/jira/backlog` | Pull backlog |
| GET | `/integrations/{project_id}/jira/sprint` | Pull sprint |
| POST | `/integrations/{project_id}/jira/chat` | JIRA chat (SSE) |

### Knowledge & Code
| Method | Endpoint | Description |
|---|---|---|
| POST | `/knowledge/{project_id}/repo` | Connect git repo |
| POST | `/knowledge/{project_id}/repo/sync` | Pull latest |
| GET | `/knowledge/{project_id}/repo` | Repo status |
| DELETE | `/knowledge/{project_id}/repo` | Disconnect |
| GET | `/knowledge/{project_id}/knowledge/stats` | Chunk count |
| DELETE | `/knowledge/{project_id}/knowledge` | Clear embeddings |

### Platform
| Method | Endpoint | Description |
|---|---|---|
| GET | `/audit` | Audit log (paginated) |
| GET | `/health` | Health check |

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Anthropic API key |
| `DATABASE_URL` | Yes | — | PostgreSQL async URL |
| `JWT_SECRET` | Yes | — | 32+ char random secret |
| `POSTGRES_USER` | No | `postgres` | DB username |
| `POSTGRES_PASSWORD` | No | `postgres` | DB password |
| `POSTGRES_DB` | No | `ba_agent` | DB name |
| `JWT_EXPIRE_MINUTES` | No | `1440` | Token lifetime (24h) |
| `CORS_ORIGINS` | No | `http://localhost` | Allowed CORS origins |
| `APP_ENV` | No | `production` | `development` or `production` |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING` |
| `RATE_LIMIT_CHAT` | No | `20/minute` | Chat rate limit per IP |
| `RATE_LIMIT_UPLOAD` | No | `10/minute` | Upload rate limit per IP |

> JIRA credentials are stored encrypted per-project in the database — not in `.env`.

---

## Running Tests

```bash
cd backend
pytest
```

Tests use **in-memory SQLite** — no PostgreSQL or Anthropic API key needed.

| Test file | What it covers |
|---|---|
| `test_auth.py` | Register, login, /me, bad tokens (7 tests) |
| `test_projects.py` | Full CRUD, ownership enforcement (8 tests) |
| `test_requirements.py` | CRUD + version increment (5 tests) |
| `test_intent_classifier.py` | All 9 intents, 27 parametrised cases |
| `test_document_tools.py` | DOCX/PDF bytes, markdown stripping (8 tests) |
| `test_knowledge_tools.py` | Chunking, TXT/MD extraction (8 tests) |
| `test_audit.py` | API auth, pagination, action filter (5 tests) |

---

## Rate Limiting

| Route | Limit |
|---|---|
| `POST /chat` | 20 / minute per IP |
| `POST /upload/{id}` | 10 / minute per IP |
| All other routes | 60 / minute per IP |

Returns `429 Too Many Requests` when exceeded.

---

## Audit Logs

Key actions are written to the `audit_logs` table on every request:

| Action | Trigger |
|---|---|
| `chat` | Every `/chat` POST |
| `upload` | Every `/upload` POST |

```http
GET /audit                         # newest first
GET /audit?action=chat
GET /audit?project_id=5
GET /audit?limit=50&offset=100
```

---

## Development Phases

| Phase | Deliverables | Status |
|---|---|---|
| **Phase 1** | FastAPI skeleton, PostgreSQL, JWT auth, Orchestrator, SSE chat UI | ✅ |
| **Phase 2** | Requirements Agent, Document Agent (BRD/FRD/PRD/Stories/Guides), Epic/Story Agent, DOCX + PDF export | ✅ |
| **Phase 3** | Process Mapping Agent (Mermaid inline), Data Analysis Agent (charts inline), file upload | ✅ |
| **Phase 4** | JIRA Agent (Haiku 4.5), JiraClient REST API v3, bidirectional push/pull, JIRA config UI | ✅ |
| **Phase 5** | Knowledge Agent (ChromaDB RAG), Impact Agent (git repo analysis), KnowledgeDoc + CodeRepo models | ✅ |
| **Phase 6** | pytest suite, slowapi rate limiting, AuditLog model, production Docker + nginx, dev compose overlay | ✅ |

---

## Quick Prompt Reference

```
# Requirements Elicitation
"Elicit requirements for a patient booking system"
"Gather requirements from the finance stakeholders"

# Document Generation
"Generate a BRD for this project"
"Write a PRD for the mobile app"
"Create an FRD for the payment module"
"Create user stories for the checkout feature"
"Write a user guide for the admin dashboard"

# Epics & Stories
"Decompose the authentication feature into epics and stories"
"Break down the reporting module with story points"

# Process Mapping
"Map the customer onboarding workflow"
"Draw a swimlane diagram for order fulfilment"
"Show As-Is and To-Be checkout process"
"Create a sequence diagram for the login API"

# Data Analysis  (upload a CSV/Excel first)
"Analyse the uploaded sales data"
"Show me revenue trends as a line chart"
"What KPIs should I track from this dataset?"

# JIRA Integration  (connect JIRA in the sidebar first)
"Push the epics and stories to JIRA"
"Show me the current sprint"
"What's in the backlog?"
"Create a ticket for the login bug"

# Domain Knowledge RAG  (upload a PDF/DOCX first)
"What does the uploaded policy say about data retention?"
"Summarise the requirements spec I uploaded"
"Find any mention of SLA in the knowledge base"

# Code Impact Analysis  (connect a git repo in the sidebar first)
"What code files are impacted if we add MFA to the login flow?"
"Which modules need to change for the new payment gateway?"
"Analyse the impact of removing the legacy API endpoint"
```

---

## Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit with a clear message
4. Push and open a Pull Request

---

## License

MIT
