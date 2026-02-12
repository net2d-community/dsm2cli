from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Protocol

from ..schemas import ModelSpec


class LLMError(Exception):
    """Base error for LLM client failures."""


class LLMTransportError(LLMError):
    """Network/HTTP failures, timeouts, etc."""


class LLMResponseError(LLMError):
    """Non-2xx responses or malformed payloads from provider."""


class LLMJsonParseError(LLMError):
    """Model returned something that could not be parsed as JSON."""


@dataclass(frozen=True)
class LLMRequest:
    """
    A minimal LLM request abstraction for this project.
    We keep it intentionally small: system + user prompt, optional max_tokens.
    """
    system: str
    user: str
    max_tokens: Optional[int] = None


class LLMClient(Protocol):
    """
    Provider-agnostic client interface.
    Implementations must return a Python dict parsed from model output JSON.
    """
    def generate_json(self, req: LLMRequest, model_spec: ModelSpec) -> Dict[str, Any]:
        ...
