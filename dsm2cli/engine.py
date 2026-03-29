from __future__ import annotations

"""High-level entrypoint for the dsm2cli core.

This module exists to make the library API-ready:

- One clear call-site for clients (scripts, FastAPI, etc.)
- Responses can be exported as JSON safely via ``model_dump(mode="json")``
- Multiple response contracts can coexist (v1 and v2)
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional, Union

from .schemas import Dsm2CliRequest, Dsm2CliResponse, Dsm2CliResponseV2
from .service import (
    JudgeProtocol,
    TranslatorProtocol,
    run_dsm2cli,
    run_dsm2cli_v2,
)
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
        if self.translator is None:
            self.translator = LLMTranslator()
        if self.judge is None:
            self.judge = LLMJudge()

    def _validate_request(self, request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliRequest:
        if isinstance(request, dict):
            return Dsm2CliRequest.model_validate(request)
        return request

    def run(self, request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponse:
        """Run translation + judging and return a typed v1 response."""
        req = self._validate_request(request)

        return run_dsm2cli(
            req,
            translator=self.translator,
            judge=self.judge,
            include_policy=self.include_policy,
        )

    def run_json(self, request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
        """Run and return a JSON-serializable dict using the v1 contract."""
        resp = self.run(request)
        return resp.model_dump(mode="json")

    def run_v2(self, request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponseV2:
        """Run translation + judging and return a typed v2 response."""
        req = self._validate_request(request)

        return run_dsm2cli_v2(
            req,
            translator=self.translator,
            judge=self.judge,
        )

    def run_json_v2(self, request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
        """Run and return a JSON-serializable dict using the v2 contract."""
        resp = self.run_v2(request)
        return resp.model_dump(mode="json")


_DEFAULT_ENGINE: Optional[Dsm2CliEngine] = None


def _engine() -> Dsm2CliEngine:
    global _DEFAULT_ENGINE
    if _DEFAULT_ENGINE is None:
        _DEFAULT_ENGINE = Dsm2CliEngine()
    return _DEFAULT_ENGINE


def run(request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponse:
    """Convenience: run with a default engine using the v1 contract."""
    return _engine().run(request)


def run_json(request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
    """Convenience: run with a default engine and return v1 JSON."""
    return _engine().run_json(request)


def run_v2(request: Union[Dsm2CliRequest, JsonDict]) -> Dsm2CliResponseV2:
    """Convenience: run with a default engine using the v2 contract."""
    return _engine().run_v2(request)


def run_json_v2(request: Union[Dsm2CliRequest, JsonDict]) -> JsonDict:
    """Convenience: run with a default engine and return v2 JSON."""
    return _engine().run_json_v2(request)