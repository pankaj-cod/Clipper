# Clipper AI Editor - Quick Start Commands

This document contains all the essential commands required to run the Clipper monorepo locally for development. 

To run everything seamlessly, open multiple terminal tabs/windows at the root of the `Clipper` directory.

---

## 1. Start Infrastructure (Database & Redis)
Before running the backend, you must spin up the PostgreSQL database (with `pgvector`) and the Redis message broker via Docker.

**Requirement:** Ensure [Docker Desktop](https://www.docker.com/products/docker-desktop/) is running on your machine.

```bash
docker compose up postgres redis -d
```
*(The `-d` flag runs them in the background.)*

---

## 2. Run the Backend API (FastAPI)
The backend requires the Python virtual environment. It handles API requests, WebSocket connections, and database interactions.

```bash
# 1. Activate the virtual environment
source apps/backend/.venv/bin/activate

# 2. Run the FastAPI development server
uvicorn apps.backend.app.main:app --reload --port 8000
```
- **API Docs:** [http://localhost:8000/api/docs](http://localhost:8000/api/docs)

---

## 3. Start Background Workers (Celery)
Celery handles the heavy async tasks like video rendering, FFmpeg processes, and AI transcriptions. 

*(Open a new terminal tab)*
```bash
# 1. Activate the virtual environment
source apps/backend/.venv/bin/activate

# 2. Start the Celery worker for both video and AI queues
cd apps/backend
celery -A app.workers.celery_app worker -Q video,ai --loglevel=info
```

---

## 4. Run Task Monitoring Dashboard (Flower)
Flower provides a web UI to monitor the background Celery workers and view the progress of video editing tasks.

*(Open a new terminal tab)*
```bash
# 1. Activate the virtual environment
source apps/backend/.venv/bin/activate

# 2. Start the Flower dashboard
cd apps/backend
celery -A app.workers.celery_app flower --port=5555
```
- **Dashboard UI:** [http://localhost:5555](http://localhost:5555)

---

## 5. Start the Frontend (Next.js)
The frontend is built with React and Tailwind CSS. It communicates directly with the FastAPI backend.

*(Open a new terminal tab)*
```bash
cd apps/frontend
npm run dev
```
- **Web App:** [http://localhost:3000](http://localhost:3000)

---

## 💡 Pro-Tip: Running Everything via Docker (Alternative)
If you do not want to run 5 separate terminal tabs natively, you can spin up the entire stack using our pre-configured Docker Compose file (Note: this isolates the Python environment in containers).

```bash
docker compose up --build
```
*(This will launch the Frontend, Backend, Redis, Postgres, Celery, and Flower simultaneously).*
