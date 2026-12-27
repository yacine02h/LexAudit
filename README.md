<div align="center">

# ⚖️ LexAudit / ClauseGraph

**Multi-Step AI Contract Auditing Agent built with LangGraph, FastAPI, and React + TypeScript**

[![CI](https://img.shields.io/github/actions/workflow/status/OWNER/LexAudit/ci.yml?label=CI&logo=github)](https://github.com/OWNER/LexAudit/actions)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph%20%2B%20HITL-1C3C3C?logo=langchain)](https://langchain-ai.github.io/langgraph/)
[![FastAPI](https://img.shields.io/badge/FastAPI-SSE%20Streaming-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React + TypeScript](https://img.shields.io/badge/React-TypeScript%20%2B%20Tailwind-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*Structured, parallel, and human-verified contract auditing — eliminating single-prompt LLM hallucinations.*

</div>

---

## 🎯 Why LexAudit?

Reviewing employment, lease, partnership, or NDA contracts is tedious and error-prone. Sending an entire 20-page contract into a single LLM prompt leads to missed clauses, inconsistent risk scoring, and hallucinations.

**LexAudit** solves this with a deterministic, multi-step **LangGraph** workflow:
- Splits contracts into structured clauses (`PDF`, `DOCX`, `TXT`).
- Runs **parallel policy checks** (Legal Risks, Financial Terms, Missing Mandatory Clauses) against pluggable JSON rulesets — including **Algerian Labor Law (Law No. 90-11)** and **Corporate NDA**.
- Streams every graph node live to the React UI via **Server-Sent Events (SSE)**.
- Pauses at a **Human-in-the-Loop (HITL)** checkpoint so a legal reviewer can **Approve**, **Reject**, **Edit** side-by-side redlines, or **Revise** before exporting the final audit report.

---

## 🧠 LangGraph Architecture

```mermaid
flowchart TD
    A["Upload Contract (PDF / DOCX / TXT) via FastAPI"] --> B["1. Ingest & Clause Splitter"]
    B --> C["2. Classifier: Contract Type & Ruleset"]
    C --> D1["3a. Legal Risk Node"]
    C --> D2["3b. Financial Terms Node"]
    C --> D3["3c. Missing Clauses Node"]
    D1 & D2 & D3 --> E["4. Redline & Suggestion Generator"]
    E --> F{"5. Human-in-the-Loop Review<br/>(interrupt_before)"}
    F -- "Revise / Feedback" --> E
    F -- "Approve" --> G["6. Final Audit Report Export (MD / JSON)"]
```

---

## ✨ Key Features

| Feature | Implementation |
| :--- | :--- |
| **Multi-Step Agent Graph** | `StateGraph` with explicit nodes and typed state (`AuditState`) |
| **Parallel Policy Checking** | Fan-out from `classifier` to `legal_risk`, `financial_terms`, and `missing_clauses` |
| **Human-in-the-Loop Checkpoints** | `MemorySaver` checkpointer + `interrupt_before=["human_review"]` with revision loops |
| **Side-by-Side Redlining** | Interactive diff view in React + TypeScript with inline editing |
| **Plug-in Rulesets** | Drop-in JSON rulesets (`general_nda.json`, `dz_labor_law.json`) |
| **Real-Time SSE Streaming** | Live execution trace streamed from FastAPI `StreamingResponse` |
| **Zero-Key Local Mode** | Works out-of-the-box with the deterministic ruleset engine, or set `OPENAI_API_KEY` for LLM-refined redlines |

---

## 📁 Repository Structure

```text
LexAudit/
├── .github/workflows/ci.yml        # Automated pytest + TypeScript/Vite CI
├── backend/                        # Python + FastAPI + LangGraph
│   ├── app/
│   │   ├── api/routes.py           # Upload, SSE stream, HITL review, report export
│   │   ├── graph/
│   │   │   ├── state.py            # TypedDicts (AuditState, RiskFinding, RedlineItem)
│   │   │   ├── nodes.py            # Split, classify, parallel analyzers, redlines, export
│   │   │   └── workflow.py         # Compiled StateGraph with checkpointer & interrupt
│   │   ├── rulesets/               # Plug-in policy & law JSON files
│   │   │   ├── general_nda.json
│   │   │   └── dz_labor_law.json
│   │   ├── services/parser.py      # PDF / DOCX / TXT clause extractor
│   │   └── main.py                 # FastAPI app & CORS config
│   ├── tests/test_audit_flow.py    # End-to-end HITL & SSE integration tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/                       # React + TypeScript + Tailwind CSS
│   ├── src/
│   │   ├── components/
│   │   │   ├── UploadPanel.tsx     # File upload, paste text, 1-click samples
│   │   │   ├── AgentTrace.tsx      # Live LangGraph pipeline visualization
│   │   │   └── ClauseDiff.tsx      # Side-by-side redline diff & approval controls
│   │   ├── types/audit.ts
│   │   └── App.tsx
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── LICENSE
└── README.md
```

---

## 🚀 Quick Start

### Option 1: Local Development

#### 1. Backend (FastAPI + LangGraph)
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

> **Optional LLM Mode:** Copy `backend/.env.example` to `backend/.env` and set `OPENAI_API_KEY` (and optionally `OPENAI_BASE_URL` / `OPENAI_MODEL`) to enable LLM-refined redline drafting. Without a key, LexAudit uses its deterministic ruleset engine.

#### 2. Frontend (React + TypeScript)
```bash
cd frontend
npm install
npm run dev
```

Open **[http://localhost:5173](http://localhost:5173)** in your browser.

---

### Option 2: Docker Compose
```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API Docs (Swagger): `http://localhost:8000/docs`

---

## 🔌 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check |
| `GET` | `/api/rulesets` | List available JSON rulesets |
| `POST` | `/api/audit/upload` | Upload `PDF`/`DOCX`/`TXT` or `raw_text` to create an audit thread |
| `GET` | `/api/audit/{thread_id}/stream` | Stream LangGraph node updates via SSE until HITL checkpoint |
| `GET` | `/api/audit/{thread_id}/state` | Retrieve current checkpointed graph state |
| `POST` | `/api/audit/{thread_id}/review` | Submit HITL redline statuses + `approve` or `revise` decision |
| `GET` | `/api/audit/{thread_id}/export?format=md\|json` | Export final approved audit report |

---

## 🧩 Adding Custom Rulesets

Drop a new `.json` file into `backend/app/rulesets/` following this schema:

```json
{
  "id": "dz_commercial_lease",
  "name": "Algerian Commercial Lease Policy",
  "name_ar": "سياسة عقد الكراء التجاري",
  "jurisdiction": "Algeria (DZ)",
  "rules": [
    {
      "id": "LEASE-01",
      "category": "legal_risk",
      "title": "Uncapped Annual Rent Escalation",
      "severity": "high",
      "keywords": ["unlimited increase", "زيادة غير محدودة"],
      "description": "Rent indexation should be capped or tied to a clear formula.",
      "suggested_redline": "Annual rent adjustment shall not exceed..."
    }
  ],
  "required_clauses": [
    {
      "id": "LEASE-REQ-01",
      "title": "Maintenance & Repairs Allocation",
      "keywords": ["maintenance", "صيانة"],
      "severity": "medium",
      "suggested_clause": "Major structural repairs remain the Landlord's responsibility..."
    }
  ]
}
```
It is automatically discovered by `GET /api/rulesets` and selectable in the UI.

---

## 🧪 Running Tests

```bash
# Backend integration tests (LangGraph HITL + SSE + Rulesets)
cd backend
pytest -v

# Frontend type-check & production build
cd frontend
npm run build
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
