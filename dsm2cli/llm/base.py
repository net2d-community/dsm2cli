"""Base types and exceptions for dsm2cli LLM clients.

This module defines the minimal provider-independent contract used by the
translator and judge stages. Concrete clients may talk to different providers,
but they must expose the same request, result, token usage, and error semantics.
"""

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


@dataclass(frozen=True)
class LLMTokenUsage:
    """Normalized token usage (when the provider returns it)."""
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


@dataclass(frozen=True)
class LLMResult:
    """Result of a single LLM call."""
    data: Dict[str, Any]
    usage: Optional[LLMTokenUsage] = None


class LLMClient(Protocol):
    """
    Provider-agnostic client interface.

    Implementations must return:
    - `data`: a Python dict parsed from model output JSON.
    - `usage`: optional token usage, when the provider returns it.
    """

    def generate_json(self, req: LLMRequest, model_spec: ModelSpec) -> LLMResult:
        """Generate a JSON response for a model request.
        
        Concrete clients must return an LLMResult with parsed JSON content and optional
        token usage metadata. Implementations should raise LLMError subclasses for
        transport, response-shape, or parsing failures.
        """
        ...
