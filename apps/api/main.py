from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dsm2cli.engine import Dsm2CliEngine
from dsm2cli.schemas import Dsm2CliRequest, Dsm2CliResponse, Dsm2CliResponseV2

# Load .env from repo root BEFORE creating the engine (important for --reload too)
ROOT = Path(__file__).resolve().parents[2]  # apps/api/main.py -> repo root
load_dotenv(dotenv_path=ROOT / ".env", override=False)


def _cors_origins() -> List[str]:
    """
    Read allowed origins from DSM2CLI_CORS_ORIGINS (comma-separated).
    If unset or '*', allow all origins (MVP demo).
    """
    raw = os.getenv("DSM2CLI_CORS_ORIGINS", "*").strip()
    if raw == "" or raw == "*":
        return ["*"]
    return [o.strip() for o in raw.split(",") if o.strip()]


app = FastAPI(
    title="dsm2cli API",
    version="0.2.0",
    description="Web API wrapper for the dsm2cli core library (DSM -> CLI + multi-judge voting).",
)

# CORS (needed for browser UI)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_engine: Optional[Dsm2CliEngine] = None


@app.on_event("startup")
def _startup() -> None:
    global _engine
    # Engine reads env vars (providers/keys) during initialization, so do it after load_dotenv
    _engine = Dsm2CliEngine()


@app.get("/healthz")
def healthz() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/translate", response_model=Dsm2CliResponse)
def translate_v1(request: Dsm2CliRequest) -> Dict[str, Any]:
    assert _engine is not None
    # Pydantic validation happens at request parsing time (Dsm2CliRequest).
    # Returning dict keeps serialization fast; response_model keeps OpenAPI accurate.
    return _engine.run_json(request)


@app.post("/v2/translate", response_model=Dsm2CliResponseV2)
def translate_v2(request: Dsm2CliRequest) -> Dict[str, Any]:
    assert _engine is not None
    # Same request contract as v1, but serialized with the v2 response shape.
    return _engine.run_json_v2(request)