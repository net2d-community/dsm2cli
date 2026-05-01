"""OpenAI-compatible LLM client implementation.

This module provides the provider adapter used by translator and judge stages.
It supports multiple OpenAI-compatible APIs through provider-specific
environment variables, normalizes JSON responses, extracts token usage metadata,
and converts transport or response failures into dsm2cli LLM exceptions.

The client is intentionally generic: it does not interpret DSMs, generate
semantic votes, aggregate results, or apply any network configuration.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from .base import (
    LLMClient,
    LLMError,
    LLMJsonParseError,
    LLMRequest,
    LLMResponseError,
    LLMTransportError,
    LLMResult,
    LLMTokenUsage,
)
from ..schemas import ModelSpec


def _extract_first_json_object(text: str) -> str | None:
    """
    Extract the first top-level JSON object substring by scanning balanced braces.
    Returns the substring or None if not found.
    """
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_str = False
    escape = False

    for i in range(start, len(text)):
        ch = text[i]

        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue

        # not in string
        if ch == '"':
            in_str = True
            continue

        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]

    return None


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Return the first configured environment variable from a list.
    
    This helper supports provider-specific configuration by checking multiple
    candidate variable names in order. It returns None when no candidate is defined.
    """
    v = os.getenv(name)
    if v is None or v.strip() == "":
        return default
    return v.strip()


def _parse_json_strict(text: str) -> Dict[str, Any]:
    """
    Parse JSON from model output.
    Strategy:
      1) Try direct json.loads.
      2) If fails, try extracting the first {...} JSON object.
    """
    text = text.strip()

    # 1) direct
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
        raise LLMJsonParseError("Model returned JSON but not an object (expected dict).")
    except json.JSONDecodeError:
        pass

    # 2) extract first balanced {...}
    candidate = _extract_first_json_object(text)
    if not candidate:
        raise LLMJsonParseError("Could not locate a JSON object in model output.")

    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            return data
        raise LLMJsonParseError("Extracted JSON but not an object (expected dict).")
    except json.JSONDecodeError as e:
        raise LLMJsonParseError(f"Failed to parse extracted JSON object: {e}") from e




def _parse_usage(resp: Dict[str, Any]) -> LLMTokenUsage | None:
    """Extract token usage from an OpenAI-compatible response when available."""
    u = resp.get("usage")
    if not isinstance(u, dict):
        return None

    def _as_int(v: Any) -> int | None:
        if isinstance(v, bool):
            return None
        if isinstance(v, int):
            return v
        if isinstance(v, float) and v.is_integer():
            return int(v)
        return None

    prompt = _as_int(u.get("prompt_tokens")) or _as_int(u.get("input_tokens"))
    completion = _as_int(u.get("completion_tokens")) or _as_int(u.get("output_tokens"))
    total_raw = _as_int(u.get("total_tokens"))


    # Normalize total_tokens: always prompt+completion when both are available.

    total = (prompt + completion) if (prompt is not None and completion is not None) else total_raw
    if prompt is None and completion is None and total is None:
        return None

    return LLMTokenUsage(prompt_tokens=prompt, completion_tokens=completion, total_tokens=total)


@dataclass(frozen=True)
class ProviderConfig:
    """Resolved provider configuration for an OpenAI-compatible endpoint.
    
    Attributes:
        api_key: API credential used in the Authorization header.
        base_url: Provider base URL, usually ending in /v1 or an equivalent
            OpenAI-compatible endpoint prefix.
    """
    base_url: str
    api_key: str


class OpenAICompatibleClient(LLMClient):
    """
    Minimal OpenAI-compatible Chat Completions client.

    Works with (OpenAI-compatible Chat Completions):
      - OpenAI   (default base_url=https://api.openai.com/v1)
      - DeepSeek (default base_url=https://api.deepseek.com/v1)
      - Gemini   (default base_url=https://generativelanguage.googleapis.com/v1beta/openai/)
      - xAI Grok (default base_url=https://api.x.ai/v1)

    Uses JSON mode via response_format={"type":"json_object"} when supported.

    Notes:
    - Some OpenAI GPT-5* models may reject sampling params (temperature/top_p).
      We defensively omit them for openai + gpt-5* (except gpt-5.2*).
    - Timeout is configurable via DSM2CLI_LLM_TIMEOUT_S.
    """

    def __init__(
        self,
        *,
        timeout_s: float = 120.0,
        user_agent: str = "dsm2cli/0.1",
    ) -> None:
        """Initialize the OpenAI-compatible client.
        
        Args:
            timeout_s: HTTP timeout in seconds for provider requests.
            max_retries: Number of retry attempts after the initial request for
                transport-level failures or retryable provider responses.
            retry_backoff_s: Base delay between retries.
        """
        retry_max_attempts = _get_env("DSM2CLI_LLM_RETRY_MAX_ATTEMPTS", "3")
        retry_backoff_s = _get_env("DSM2CLI_LLM_RETRY_BACKOFF_S", "2.0")

        try:
            self._retry_max_attempts = max(1, int(retry_max_attempts))
        except ValueError:
            self._retry_max_attempts = 3

        try:
            self._retry_backoff_s = float(retry_backoff_s or "2.0")
        except ValueError:
            self._retry_backoff_s = 2.0

        # Allow override via env (handy for local dev)
        timeout_env = _get_env("DSM2CLI_LLM_TIMEOUT_S")
        if timeout_env:
            try:
                timeout_s = float(timeout_env)
            except ValueError:
                # keep default if invalid
                pass

        self._timeout_s = timeout_s
        self._user_agent = user_agent

        # Provider configs via env (MVP)
        self._providers: Dict[str, ProviderConfig] = {}

        openai_base = _get_env("OPENAI_BASE_URL", "https://api.openai.com/v1")
        openai_key = _get_env("OPENAI_API_KEY")
        if openai_key:
            self._providers["openai"] = ProviderConfig(base_url=openai_base, api_key=openai_key)

        deepseek_base = _get_env("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        deepseek_key = _get_env("DEEPSEEK_API_KEY")
        if deepseek_key:
            self._providers["deepseek"] = ProviderConfig(base_url=deepseek_base, api_key=deepseek_key)

        # Gemini (OpenAI-compatible)
        # Docs use: base_url="https://generativelanguage.googleapis.com/v1beta/openai/" with Authorization: Bearer <key>
        gemini_base = _get_env("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
        gemini_key = _get_env("GEMINI_API_KEY")
        if gemini_key:
            self._providers["gemini"] = ProviderConfig(base_url=gemini_base, api_key=gemini_key)

        # xAI (Grok) OpenAI-compatible
        # Base for routes is https://api.x.ai with /v1/... endpoints; we default to https://api.x.ai/v1
        xai_base = _get_env("XAI_BASE_URL", "https://api.x.ai/v1")
        xai_key = _get_env("XAI_API_KEY")
        if xai_key:
            self._providers["xai"] = ProviderConfig(base_url=xai_base, api_key=xai_key)

        # Provider aliases (for convenience)
        if "xai" in self._providers:
            self._providers["grok"] = self._providers["xai"]
        if "gemini" in self._providers:
            self._providers["google"] = self._providers["gemini"]

    def _provider_config(self, provider: str) -> ProviderConfig:
        """Resolve API key and base URL for a provider.
        
        The provider name from ModelSpec determines which environment variables are
        consulted. Missing configuration is reported as a response-level LLM error so
        callers can surface the failure in structured pipeline artifacts.
        """
        key = (provider or "").strip().lower()
        if key not in self._providers:
            raise LLMError(
                f"Provider '{provider}' not configured. "
                f"Set env vars for it (e.g., OPENAI_API_KEY / DEEPSEEK_API_KEY / GEMINI_API_KEY / XAI_API_KEY)."
            )
        return self._providers[key]

    def _post(self, url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> httpx.Response:
        """Send one HTTP POST request to the provider endpoint.
        
        This method performs a single request without retry orchestration. Retry policy
        is implemented by _post_with_retry.
        """
        timeout = httpx.Timeout(
            connect=10.0,
            read=self._timeout_s,
            write=20.0,
            pool=10.0,
        )
        with httpx.Client(timeout=timeout) as client:
            return client.post(url, headers=headers, json=payload)

    def _post_with_retry(self, url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> httpx.Response:
        """Send a provider request with retry handling.
        
        Retries are intended for transient transport errors or temporary provider-side
        failures. The method does not retry schema, JSON, or semantic validation errors,
        because those indicate invalid responses rather than temporary availability.
        """
        last_exc: Exception | None = None

        for attempt in range(1, self._retry_max_attempts + 1):
            try:
                response = self._post(url, headers, payload)
            except httpx.ReadTimeout as e:
                last_exc = e
                if attempt >= self._retry_max_attempts:
                    raise LLMTransportError(f"HTTP request read timed out: {e}") from e
                time.sleep(self._retry_backoff_s * attempt)
                continue
            except httpx.RequestError as e:
                last_exc = e
                if attempt >= self._retry_max_attempts:
                    raise LLMTransportError(f"HTTP request failed: {e}") from e
                time.sleep(self._retry_backoff_s * attempt)
                continue

            if response.status_code != 429 or attempt >= self._retry_max_attempts:
                return response

            retry_after = response.headers.get("retry-after")
            try:
                sleep_s = float(retry_after) if retry_after is not None else (self._retry_backoff_s * attempt)
            except ValueError:
                sleep_s = self._retry_backoff_s * attempt
            time.sleep(max(0.0, sleep_s))

        raise LLMTransportError(f"HTTP request failed after retries: {last_exc}")

    def generate_json(self, req: LLMRequest, model_spec: ModelSpec) -> LLMResult:
        """Generate and parse a JSON object from an OpenAI-compatible provider.
        
        The method sends a chat-completions-style request, extracts the model response,
        parses the first JSON object, and returns both parsed content and token usage
        metadata when available.
        
        Raises:
            LLMTransportError: For connectivity, timeout, or HTTP transport failures.
            LLMResponseError: For provider responses that cannot satisfy the expected
                response shape.
            LLMJsonParseError: For responses that do not contain valid JSON.
        """
        provider = (model_spec.provider or "").strip().lower()
        cfg = self._provider_config(provider)

        url = cfg.base_url.rstrip("/") + "/chat/completions"

        temperature = model_spec.params.get("temperature", None)
        top_p = model_spec.params.get("top_p", None)

        model_name = (model_spec.model or "").strip().lower()

        # Defensive param caps for OpenAI GPT-5 family models (MVP)
        # Some models reject sampling params; avoid 400s.
        if provider == "openai":
            if model_name.startswith("gpt-5") and not model_name.startswith("gpt-5.2"):
                temperature = None
                top_p = None

        payload: Dict[str, Any] = {
            "model": model_spec.model,
            "messages": [
                {"role": "system", "content": req.system},
                {"role": "user", "content": req.user},
            ],
            # JSON mode (simple and effective for MVP)
            "response_format": {"type": "json_object"},
        }

        if req.max_tokens is not None:
            payload["max_tokens"] = req.max_tokens

        # Only include if explicitly set (avoid surprising defaults)
        if temperature is not None:
            payload["temperature"] = temperature
        if top_p is not None:
            payload["top_p"] = top_p

        headers = {
            "Authorization": f"Bearer {cfg.api_key}",
            "Content-Type": "application/json",
            "User-Agent": self._user_agent,
        }

        r = self._post_with_retry(url, headers, payload)

        # Some providers may not support response_format/json-mode.
        # If we get a 4xx mentioning response_format, retry once without it.
        if r.status_code in (400, 404, 422):
            body = r.text.lower()
            if "response_format" in body and "response_format" in payload:
                payload2 = dict(payload)
                payload2.pop("response_format", None)
                r = self._post_with_retry(url, headers, payload2)

        if r.status_code < 200 or r.status_code >= 300:
            body = r.text.strip()
            raise LLMResponseError(f"Provider returned HTTP {r.status_code}: {body}")

        try:
            resp = r.json()
        except json.JSONDecodeError as e:
            raise LLMResponseError(f"Provider returned non-JSON response body: {e}") from e

        # OpenAI-compatible Chat Completions format:
        # resp["choices"][0]["message"]["content"]
        try:
            content = resp["choices"][0]["message"]["content"]
            if content is None:
                raise KeyError("choices[0].message.content is null")
        except (KeyError, IndexError, TypeError) as e:
            raise LLMResponseError(f"Unexpected response structure: {e}. Raw: {resp}") from e

        if not isinstance(content, str):
            raise LLMResponseError(f"Expected message.content as string, got: {type(content)}")

        data = _parse_json_strict(content)
        usage = _parse_usage(resp)
        return LLMResult(data=data, usage=usage)
