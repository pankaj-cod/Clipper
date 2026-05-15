# 🎬 Clipper — AI-Powered Video Editor

<div align="center">

![Clipper](https://img.shields.io/badge/Clipper-v1.0.0-blue?style=for-the-badge)
![Next.js](https://img.shields.io/badge/Next.js-15-black?style=for-the-badge&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker)

**AI-powered video editing platform. Transcribe, semantically search, and edit footage with natural language.**

</div>

---

## ✨ Features

| Feature | Stack |
|---|---|
| 🗂 Video upload pipeline | FastAPI + multipart streaming |
| 🎙 Speech-to-text transcription | WhisperX (word-level, diarized) |
| 🔍 Semantic search over transcript | sentence-transformers + pgvector |
| 🤖 AI edit agent | LangGraph + LangChain (GPT-4o / Claude) |
| 🎞 Video processing & export | FFmpeg |
| ⚡ Real-time collaboration | WebSocket rooms |
| 📋 Background processing | Celery + Redis (3 queues) |
| 🗄 Relational + vector DB | PostgreSQL + pgvector |
| 🎨 Modern editor UI | Next.js 15, Tailwind CSS, Zustand |

---

## 🏗 Architecture

```
clipper/
├── apps/
│   ├── frontend/              # Next.js 15 (App Router, TypeScript, Tailwind)
│   │   └── src/
│   │       ├── app/           # Pages (App Router)
│   │       │   ├── (auth)/    # Login, Register
│   │       │   └── (dashboard)/  # Editor, Projects
│   │       ├── components/    # UI components
│   │       │   ├── editor/    # ClipCard, Timeline, etc.
│   │       │   ├── upload/    # UploadZone
│   │       │   └── ui/        # Primitives
│   │       ├── hooks/         # useWebSocket, useUpload, useProjects
│   │       ├── lib/           # api.ts (Axios), utils.ts
│   │       ├── store/         # Zustand stores (auth, editor)
│   │       └── types/         # Shared TypeScript types
│   │
│   └── backend/               # FastAPI + Python 3.12
│       ├── app/
│       │   ├── api/v1/routes/ # auth, projects, clips, upload, timeline, export, ai
│       │   ├── core/          # config, security (JWT), logging, dependencies
│       │   ├── db/            # SQLAlchemy async session manager
│       │   ├── models/        # ORM models (User, Project, Clip, Timeline, ExportJob)
│       │   ├── schemas/       # Pydantic schemas
│       │   ├── services/
│       │   │   ├── ai/        # TranscriptionService, EmbeddingService, ClipperAgent
│       │   │   └── video/     # VideoProcessor (FFmpeg), VideoExporter
│       │   ├── tasks/         # Celery tasks (video_tasks, ai_tasks)
│       │   ├── websockets/    # ConnectionManager, event dispatcher
│       │   └── workers/       # celery_app factory
│       ├── alembic/           # DB migrations
│       └── tests/             # pytest integration & unit tests
│
├── infra/
│   ├── docker/postgres/       # init.sql (pgvector, uuid-ossp)
│   └── nginx/                 # Reverse proxy config
│
├── scripts/
│   └── setup.sh               # One-shot dev bootstrap
├── docker-compose.yml
└── .env.example
```

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Node.js ≥ 20
- Python 3.12
- FFmpeg (for local dev without Docker)

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/clipper.git
cd clipper

cp .env.example .env
# Edit .env — set OPENAI_API_KEY or ANTHROPIC_API_KEY, JWT_SECRET, etc.
```

### 2. Start Everything with Docker

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/api/docs |
| Flower (Celery) | http://localhost:5555 |

### 3. Local Development (without Docker)

```bash
# Bootstrap (installs all deps, creates .env)
./scripts/setup.sh

# Start infrastructure
docker compose up postgres redis -d

# Backend
cd apps/backend
source .venv/bin/activate
alembic upgrade head           # run DB migrations
uvicorn app.main:app --reload  # http://localhost:8000

# Frontend (new terminal)
cd apps/frontend
npm run dev                    # http://localhost:3000
```

---

## ⚙️ Environment Variables

See [`.env.example`](.env.example) for all variables. Key ones:

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL async DSN |
| `REDIS_URL` | Redis connection for caching |
| `CELERY_BROKER_URL` | Redis for Celery broker |
| `OPENAI_API_KEY` | For GPT-4o AI editor |
| `ANTHROPIC_API_KEY` | Alternative: Claude |
| `HUGGINGFACE_API_KEY` | For WhisperX diarization |
| `WHISPER_MODEL` | `tiny` / `base` / `small` / `medium` / `large` |
| `JWT_SECRET` | Long random string — **change in production** |
| `SECRET_KEY` | App-level secret — **change in production** |

---

## 🔌 API Reference

### REST Endpoints (`/api/v1/`)

| Method | Path | Description |
|---|---|---|
| `POST` | `/auth/register` | Create account |
| `POST` | `/auth/login` | Login → JWT tokens |
| `POST` | `/auth/refresh` | Refresh access token |
| `GET` | `/projects/` | List user projects |
| `POST` | `/projects/` | Create project |
| `GET/PATCH/DELETE` | `/projects/{id}` | Project CRUD |
| `POST` | `/upload/video/{project_id}` | Upload video (streaming) |
| `GET` | `/clips/{project_id}` | List clips |
| `DELETE` | `/clips/{clip_id}` | Delete clip |
| `GET/PUT` | `/timeline/{project_id}` | Get/save timeline |
| `POST` | `/export/` | Start export job |
| `GET` | `/export/{job_id}` | Poll export status |
| `POST` | `/ai/search` | Semantic transcript search |
| `POST` | `/ai/edit` | Dispatch AI edit command |

### WebSocket (`/ws/project/{project_id}`)

**Server → Client events:**

| Event | Payload |
|---|---|
| `connected` | `{ project_id }` |
| `clip.upload.progress` | `{ clip_id, progress }` |
| `clip.processing.done` | `{ clip_id, metadata }` |
| `clip.transcription.done` | `{ clip_id, segments }` |
| `timeline.updated` | `{ version, data }` |
| `export.progress` | `{ job_id, progress }` |
| `export.done` | `{ job_id, output_url }` |
| `ai.thinking` | `{ task_id, message }` |
| `ai.edit.applied` | `{ diff }` |
| `error` | `{ message }` |

**Client → Server events:**

| Event | Payload |
|---|---|
| `ping` | `{}` |
| `timeline.update` | `{ data }` |
| `ai.command` | `{ instruction, timeline }` |

---

## 🧠 AI / ML Pipeline

```
Video Upload
    │
    ▼
VideoProcessor (FFmpeg)
  ├── probe metadata
  ├── generate thumbnail
  └── dispatch → Celery [video queue]
          │
          ▼
    WhisperX [ai queue]
      ├── transcribe (word-level)
      ├── align timestamps
      └── diarize speakers
              │
              ▼
      EmbeddingService
        └── sentence-transformers → pgvector ClipSegments
                │
                ▼
          Semantic Search API (/ai/search)
          AI Edit Agent (/ai/edit)
            └── LangGraph → LLM → Timeline Operations
```

---

## 🐳 Docker Services

| Service | Image | Purpose |
|---|---|---|
| `postgres` | `pgvector/pgvector:pg16` | Database + vector store |
| `redis` | `redis:7-alpine` | Cache + Celery broker |
| `backend` | Local build | FastAPI API server |
| `celery_worker` | Local build | Task processor (3 queues) |
| `celery_beat` | Local build | Scheduler |
| `flower` | Local build | Celery monitoring UI |
| `frontend` | Local build | Next.js dev server |
| `nginx` | `nginx:alpine` | Reverse proxy (prod profile) |

---

## 🧪 Testing

```bash
# Backend tests
cd apps/backend
source .venv/bin/activate
pytest tests/ -v --cov=app

# Frontend type-check
cd apps/frontend
npm run type-check
npm run lint
```

---

## 📦 Tech Stack Summary

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 15, TypeScript, Tailwind CSS, Zustand + Immer |
| **Backend** | FastAPI, Python 3.12, Pydantic v2, SQLAlchemy 2 async |
| **AI/ML** | LangGraph, LangChain, WhisperX, sentence-transformers |
| **Video** | FFmpeg (probe, thumbnail, HLS, export) |
| **Queue** | Celery + Redis (default / video / ai queues) |
| **Database** | PostgreSQL 16 + pgvector |
| **Auth** | JWT (access + refresh tokens), bcrypt |
| **Realtime** | WebSocket rooms per project |
| **Infra** | Docker Compose, Nginx, Alembic migrations |
| **Monorepo** | npm workspaces + Turborepo |

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit changes: `git commit -m 'feat: add my feature'`
4. Push and open a PR

---

## 📄 License

MIT © Clipper Team
