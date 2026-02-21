"""dsm2cli package.

This project is intentionally split into:

- a **core library** (this package), importable from other Python projects
- thin clients (scripts/, future FastAPI app, etc.)

For most use cases, the recommended entrypoint is :class:`~dsm2cli.engine.Dsm2CliEngine`.
"""

from .engine import Dsm2CliEngine, run, run_json

__all__ = [
    "Dsm2CliEngine",
    "run",
    "run_json",
]