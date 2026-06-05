"""
HTTP API for the Multi-Stage Generation Pipeline.

Serves the web UI and exposes POST /api/generate for prompt → JSON.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
FRONTEND = ROOT / "frontend"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

app = FastAPI(
    title="Multi-Stage Pipeline API",
    description="Natural language requirements → executable app configuration (DB, API, UI, Auth)",
    version="1.0.0",
)


@app.on_event("startup")
def _startup_init_db():
    """Initialize Postgres tables if DATABASE_URL is configured."""
    try:
        from runtime.db_store import init_db

        init_db()
    except Exception:
        # If DATABASE_URL isn't set or DB isn't reachable, keep the API working.
        # This still allows pipeline generation without persistence.
        pass


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):

    prompt: str = Field(..., min_length=1, description="Natural language requirements")
    verbose: bool = Field(default=True, description="Include pipeline stage metrics")


class GenerateResponse(BaseModel):
    success: bool
    duration_seconds: float
    result: Dict[str, Any]


def _run_pipeline(prompt: str) -> Dict[str, Any]:
    from stages.refinement_layer import PipelineOrchestrator

    return PipelineOrchestrator.generate(prompt.strip())


def _format_for_ui(raw: Dict[str, Any], duration: float, verbose: bool) -> Dict[str, Any]:
    """Shape pipeline output for the frontend."""
    stages = raw.get("pipeline_stages", {})
    output = {
        "execution": {
            "success": raw.get("success", False),
            "duration_seconds": round(duration, 3),
            "blocked_reason": raw.get("blocked_reason"),
            "conflict_detected": raw.get("conflict_detected", False),
            "clarification_required": raw.get("clarification_required", False),
        },
        "pipeline_stages": stages if verbose else None,
        "clarification_questions": raw.get("clarification_questions", []),
        "contradiction_report": raw.get("contradiction_report"),
        "errors": raw.get("errors", []),
        "repairs": raw.get("repairs", []),
        "warnings": raw.get("warnings", []),
        "output": raw.get("output"),
        "intermediate_representations": raw.get("intermediate_representations"),
    }
    if raw.get("error"):
        output["error"] = raw["error"]
    if raw.get("requirements"):
        output["requirements"] = raw["requirements"]
    return output


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "multi-stage-pipeline"}


@app.post("/api/generate", response_model=GenerateResponse)
def generate(body: GenerateRequest):
    prompt = body.prompt.strip()
    if len(prompt) < 10:
        raise HTTPException(
            status_code=400,
            detail="Prompt must be at least 10 characters. Describe features, users, and goals.",
        )

    start = time.perf_counter()
    try:
        raw = _run_pipeline(prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {exc}") from exc

    duration = time.perf_counter() - start
    formatted = _format_for_ui(raw, duration, body.verbose)
    return GenerateResponse(
        success=bool(raw.get("success")),
        duration_seconds=round(duration, 3),
        result=formatted,
    )


@app.get("/")
def index():
    index_path = FRONTEND / "index.html"
    if index_path.is_file():
        return FileResponse(index_path)
    return {"message": "Frontend not found. Build or copy frontend/ to project root."}


if FRONTEND.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND)), name="static")


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
