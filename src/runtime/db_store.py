"""Postgres persistence + simple similarity retrieval for prompt/output history.

This module is intentionally small and dependency-light (SQLAlchemy Core).
It:
- Creates required tables on startup (CREATE TABLE IF NOT EXISTS)
- Stores successful pipeline runs
- Retrieves similar successful runs via token overlap

Environment:
- DATABASE_URL: full postgres connection string
"""

from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text, create_engine, text
from sqlalchemy.engine import Engine


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _tokenize(s: str) -> List[str]:
    return [t for t in re.findall(r"\b\w+\b", (s or "").lower()) if len(t) > 1]


def _jaccard(a: List[str], b: List[str]) -> float:
    sa = set(a)
    sb = set(b)
    if not sa and not sb:
        return 0.0
    return len(sa & sb) / max(1, len(sa | sb))


def get_engine() -> Engine:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    return create_engine(db_url, pool_pre_ping=True)


def init_db() -> None:
    """Create tables if they don't exist."""
    engine = get_engine()

    # Create with plain SQL to avoid ORM migration complexity.
    # Note: JSON column type works with Postgres.
    engine.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS prompt_runs (
              id SERIAL PRIMARY KEY,
              prompt_hash TEXT NOT NULL,
              prompt TEXT NOT NULL,
              success BOOLEAN NOT NULL,
              output JSON,
              blocked_reason TEXT,
              conflict_detected BOOLEAN DEFAULT FALSE,
              clarif_required BOOLEAN DEFAULT FALSE,
              duration_seconds DOUBLE PRECISION,
              metrics JSON,
              created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
              UNIQUE(prompt_hash, created_at)
            );
            """
        )
    )

    # Helpful index for retrieval
    engine.execute(
        text(
            """
            CREATE INDEX IF NOT EXISTS idx_prompt_runs_created_at
            ON prompt_runs(created_at DESC);
            """
        )
    )


def _hash_prompt(prompt: str) -> str:
    return hashlib.sha256((prompt or "").strip().encode("utf-8")).hexdigest()


def save_prompt_run(
    *,
    prompt: str,
    success: bool,
    output: Optional[Dict[str, Any]],
    blocked_reason: Optional[str] = None,
    conflict_detected: bool = False,
    clarif_required: bool = False,
    duration_seconds: Optional[float] = None,
    metrics: Optional[Dict[str, Any]] = None,
) -> None:
    engine = get_engine()

    payload = {
        "prompt_hash": _hash_prompt(prompt),
        "prompt": prompt,
        "success": bool(success),
        "output": output,
        "blocked_reason": blocked_reason,
        "conflict_detected": bool(conflict_detected),
        "clarif_required": bool(clarif_required),
        "duration_seconds": duration_seconds,
        "metrics": metrics,
        "created_at": _utcnow(),
    }

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO prompt_runs (
                  prompt_hash, prompt, success, output, blocked_reason,
                  conflict_detected, clarif_required, duration_seconds, metrics, created_at
                ) VALUES (
                  :prompt_hash, :prompt, :success, :output, :blocked_reason,
                  :conflict_detected, :clarif_required, :duration_seconds, :metrics, :created_at
                );
                """
            ),
            payload,
        )


def find_similar_successes(prompt: str, *, limit: int = 5) -> List[Dict[str, Any]]:
    """Return up to `limit` stored successful runs ordered by simple similarity."""
    engine = get_engine()

    tokens_q = _tokenize(prompt)

    # Fetch recent successes; similarity computed in Python.
    with engine.begin() as conn:
        rows = conn.execute(
            text(
                """
                SELECT id, prompt, output, duration_seconds, metrics, created_at
                FROM prompt_runs
                WHERE success = TRUE AND output IS NOT NULL
                ORDER BY created_at DESC
                LIMIT 200;
                """
            )
        ).fetchall()

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for r in rows:
        out = {
            "id": r[0],
            "prompt": r[1],
            "output": r[2],
            "duration_seconds": r[3],
            "metrics": r[4],
            "created_at": str(r[5]),
        }
        score = _jaccard(tokens_q, _tokenize(r[1]))
        scored.append((score, out))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"similarity": s, **o} for s, o in scored[:limit] if s > 0.0]

