# SynapsAI

AI-assisted contract review and document editing in one full-stack workspace.

SynapsAI helps users upload contracts, identify risky clauses, understand why they matter, spot missing protections, and edit documents through a structured review workflow. The project combines deterministic risk rules with local LLM explanations so the core analysis remains inspectable while richer guidance stays optional.

![SynapsAI dashboard](docs/synapsai-dashboard.png)

## Highlights

- JWT-based registration and authentication
- PDF and DOCX contract ingestion
- Clause segmentation, categorization, and confidence scoring
- Explainable risk scoring with low, medium, and high severity levels
- Missing-clause detection
- Optional local AI explanations powered by Ollama
- Versioned document editor with blocks, suggestions, comments, and exports
- Responsive React dashboard with contract analytics

## Architecture

```text
React + Vite client
        |
        v
Django REST API
   |            |
   v            v
Contract       Document
analyzer       editor
   |
   +-- text extraction
   +-- clause segmentation
   +-- risk engine
   +-- optional Ollama explanation
```

## Tech stack

- Backend: Python, Django, Django REST Framework, Simple JWT
- Frontend: React, Vite, Tailwind CSS, Framer Motion, Recharts
- Documents: pdfplumber, python-docx, Mammoth, Bleach
- AI: Ollama with a configurable local model
- Storage: SQLite for development; Django ORM keeps the database portable

## Run locally

### Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173`.

For AI explanations, install [Ollama](https://ollama.com/), pull the configured model, and keep Ollama running locally. Contract analysis still works without it; only generated explanations are unavailable.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Django signing key | development-only fallback |
| `DEBUG` | Enable Django debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend origins | local Vite URLs |
| `OLLAMA_URL` | Ollama generation endpoint | `http://localhost:11434/api/generate` |
| `OLLAMA_MODEL` | Local model used for explanations | `mistral` |
| `VITE_API_BASE_URL` | Backend URL used by the frontend | `http://127.0.0.1:8000` |

## Verification

```bash
python manage.py test
cd frontend
npm run lint
npm run build
```

## Roadmap

- Background processing for large contracts
- PostgreSQL and object-storage deployment profile
- Expanded clause policy packs
- End-to-end tests for upload, analysis, and editing

