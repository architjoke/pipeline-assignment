# Deployment (Live URL)

Host the web UI + API on [Render](https://render.com) (free tier) or Docker.

## Option A: Render (recommended)

1. Push this repo to **GitHub**.
2. [render.com](https://render.com) → **New** → **Blueprint** (or Web Service).
3. Connect the repo; Render reads `render.yaml` or set manually:
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
   - **Environment:** `PYTHONPATH` = `<repo>/src` (Render root + `/src`)
4. Deploy. Your live URL will be like `https://pipeline-generator-xxxx.onrender.com`.

## Option B: Docker

```bash
docker build -t pipeline-generator .
docker run -p 8000:8000 pipeline-generator
```

Open http://localhost:8000

## Option C: Local (development)

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
set PYTHONPATH=src             # Windows cmd
# export PYTHONPATH=src        # macOS/Linux
uvicorn api.main:app --reload --port 8000
```

Open http://localhost:8000

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Web UI |
| GET | `/api/health` | Health check |
| POST | `/api/generate` | Body: `{"prompt": "...", "verbose": true}` |

## Submission checklist

- **Live URL:** Deployed Render/Docker URL in README
- **GitHub:** This repo with `src/` (pipeline), `api/` (HTTP), `frontend/` (UI), `tests/`, `docs/`
