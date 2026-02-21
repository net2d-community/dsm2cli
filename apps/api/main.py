from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from dsm2cli.engine import Dsm2CliEngine

# Load .env from repo root BEFORE creating the engine (important for --reload too)
ROOT = Path(__file__).resolve().parents[2]  # apps/api/main.py -> repo root
load_dotenv(dotenv_path=ROOT / ".env", override=False)

app = FastAPI(
    title="dsm2cli API",
    version="0.1.0",
    description="Web API wrapper for the dsm2cli core library (DSM -> CLI + multi-judge voting).",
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


@app.post("/v1/translate")
def translate(payload: Dict[str, Any]) -> JSONResponse:
    assert _engine is not None
    resp = _engine.run_json(payload)
    return JSONResponse(content=resp)