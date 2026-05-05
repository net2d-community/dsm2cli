"""Python-facing engine facade for the dsm2cli pipeline.

This module exposes a small object-oriented wrapper around the core service so
the pipeline can be executed from Python code without depending on the Web API.
It keeps construction of default translator and judge implementations in one
place while preserving the same public request/response schemas.
"""

from __future__ import annotations

"""High-level entrypoint for the dsm2cli *core*.

This module exists to make the library "API ready":

- One clear call-site for clients (scripts, FastAPI, etc.)
- Responses can be exported as JSON safely via ``model_dump(mode="json")``
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional, Union

from .schemas import Dsm2CliRequest, Dsm2CliResponse
from .service import JudgeProtocol, TranslatorProtocol, run_dsm2cli
from .translator.llm_translator import LLMTranslator
from .judge.llm_judge import LLMJudge


JsonDict = Dict[str, Any]


@dataclass
class Dsm2CliEngine:
    """Main entrypoint for consumers of this library.

    You can inject custom translator/judge implementations (e.g., stubs for tests).
    """

    translator: TranslatorProtocol = None  # type: ignore[assignment]
    judge: JudgeProtocol = None  # type: ignore[assignment]
    include_policy: bool = True

    def __post_init__(self) -> None:
        """Initialize default translator and judge implementations when omitted.
        
        Callers may inject custom translator or judge objects for tests, experiments, or
        alternative backends. When none are provided, the standard LLM-backed pipeline
        components are used.
        """
        if self.translator is None:
            self.translator = LLMTranslator()
        if self.judge is None:
            self.judge = LLMJudge()

    def run(self, request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponse:
        """Run translation + judging and return a typed response."""
        if isinstance(request, dict):
            req = Dsm2CliRequest.model_validate(request)
        else:
            req = request

        return run_dsm2cli(
            req,
            translator=self.translator,
            judge=self.judge,
            include_policy=self.include_policy,
        )

    def run_json(self, request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
        """Run and return a JSON-serializable dict (API ready)."""
        resp = self.run(request)
        return resp.model_dump(mode="json")


_DEFAULT_ENGINE: Optional[Dsm2CliEngine] = None


def _engine() -> Dsm2CliEngine:
    """Return a module-level default engine instance.
    
    The helper supports the convenience module functions while keeping the actual
    pipeline execution inside Dsm2CliEngine.
    """
    global _DEFAULT_ENGINE
    if _DEFAULT_ENGINE is None:
        _DEFAULT_ENGINE = Dsm2CliEngine()
    return _DEFAULT_ENGINE


def run(request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponse:
    """Convenience: run with a default engine."""
    return _engine().run(request)


def run_json(request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
    """Convenience: run with a default engine and return JSON-ready dict."""
    return _engine().run_json(request)
