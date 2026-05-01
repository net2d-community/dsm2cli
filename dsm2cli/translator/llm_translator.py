"""LLM-backed DSM-to-CLI translation stage.

This module renders structured Desired State Models (DSMs) into constrained
translator prompts, sends them to an OpenAI-compatible LLM provider, validates
the JSON response, and normalizes CLI lines for the public response contract.

The translator is intentionally limited to generation. It does not judge semantic
adherence, aggregate votes, execute CLI, or apply remediation. Those concerns are
handled by separate pipeline stages.
"""

from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any, Dict, Optional, List

from pydantic import ValidationError

from ..llm.base import LLMRequest, LLMTokenUsage
from ..llm.base import LLMError, LLMJsonParseError, LLMResponseError, LLMTransportError
from ..llm.openai_compatible import OpenAICompatibleClient
from ..schemas import DeviceSpec, ErrorInfo, ModelSpec, TranslationResult


def _json_pretty(obj: Any) -> str:
    """Serialize prompt inputs as stable, human-readable JSON.

    Stable formatting makes generated prompts easier to inspect in artifacts and
    reduces incidental variation when comparing executions.
    """
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False)


def _load_prompt_text(prompt_name: str) -> str:
    """Load a versioned translator prompt from the package prompts directory."""
    prompts_dir = Path(__file__).resolve().parent.parent / "prompts"
    path = prompts_dir / prompt_name
    return path.read_text(encoding="utf-8")


def _render_template(template: str, *, device_spec: DeviceSpec, dsm: Dict[str, Any]) -> str:
    """Render the translator prompt with device metadata and the DSM.

    The renderer performs deterministic placeholder substitution only. It does
    not interpret vendor-specific semantics or mutate the DSM.
    """
    rendered = template
    rendered = rendered.replace("{{DEVICE_SPEC}}", _json_pretty(device_spec.model_dump()))
    rendered = rendered.replace("{{DSM_JSON}}", _json_pretty(dsm))
    return rendered


def _normalize_cli_lines(lines: List[str]) -> List[str]:
    """
    Normalize CLI lines:
    - strip leading/trailing whitespace
    - drop empty lines
    """
    normalized: List[str] = []
    for line in lines or []:
        if line is None:
            continue
        s = str(line).strip()
        if s:
            normalized.append(s)
    return normalized


class LLMTranslator:
    """
    LLM-backed DSM -> CLI translator (MVP).

    - Uses OpenAICompatibleClient with provider/model from ModelSpec.
    - Uses prompts/translator_v1.txt
    - Returns TranslationResult parsed from the model JSON output.
    - If any error occurs, returns status="unsupported" (fail-hard, no guessing).
    """

    def __init__(
        self,
        *,
        llm_client: Optional[OpenAICompatibleClient] = None,
        prompt_filename: str = "translator_v1.txt",
        system_prompt: str = "You are DSM2CLI-TRANSLATOR.",
        max_tokens: Optional[int] = None,
    ) -> None:
        """Initialize the translator with an LLM client and prompt configuration.

        Args:
            llm_client: Optional injected client, useful for tests or alternative
                OpenAI-compatible implementations.
            prompt_filename: Prompt file loaded from dsm2cli/prompts/.
            system_prompt: System message sent to the provider.
            max_tokens: Optional generation limit forwarded to the provider.
        """
        self._llm = llm_client or OpenAICompatibleClient()
        self._template = _load_prompt_text(prompt_filename)
        self._system = system_prompt
        self._max_tokens = max_tokens

    def translate_with_usage(
        self, device: DeviceSpec, dsm: Dict[str, Any], model_spec: ModelSpec
    ) -> tuple[TranslationResult, Optional[LLMTokenUsage]]:
        """Translate a DSM into CLI and return provider token usage when available.

        The method validates the model JSON output against TranslationResult,
        normalizes successful CLI lines, and converts provider or schema failures
        into a structured unsupported TranslationResult. This fail-hard behavior
        avoids guessing when the translator cannot satisfy the contract.
        """
        try:
            user_prompt = _render_template(self._template, device_spec=device, dsm=dsm)

            req = LLMRequest(
                system=self._system,
                user=user_prompt,
                max_tokens=self._max_tokens,
            )

            res = self._llm.generate_json(req, model_spec=model_spec)
            data = res.data
            usage = res.usage

            # Validate and normalize according to our schema
            result = TranslationResult.model_validate(data)

            # Normalize CLI formatting (strip + remove empty lines)
            if result.status == "ok":
                result.cli = _normalize_cli_lines(result.cli)

            # Enforce hard rule: if status is ok, cli must be non-empty list of strings.
            if result.status == "ok" and not result.cli:
                return (
                    TranslationResult(
                        status="unsupported",
                        cli=[],
                        error=ErrorInfo(
                            type="contract",
                            message="Translator returned status=ok but an empty/blank CLI list (after normalization).",
                            where="translator",
                            provider=model_spec.provider,
                            model=model_spec.model,
                        ),
                    ),
                    usage,
                )

            return result, usage

        except (LLMTransportError, LLMResponseError, LLMJsonParseError, LLMError, ValidationError) as e:
            if os.getenv("DSM2CLI_DEBUG") == "1":
                print(f"[LLMTranslator] ERROR: {type(e).__name__}: {e}")
            return (
                TranslationResult(
                    status="unsupported",
                    cli=[],
                    error=_to_error_info(e, where="translator", model_spec=model_spec),
                ),
                None,
            )

        except Exception as e:
            if os.getenv("DSM2CLI_DEBUG") == "1":
                print(f"[LLMTranslator] ERROR: {type(e).__name__}: {e}")
            return (
                TranslationResult(
                    status="unsupported",
                    cli=[],
                    error=ErrorInfo(
                        type="unknown",
                        message=f"Unexpected translator failure: {type(e).__name__}: {e}",
                        where="translator",
                        provider=model_spec.provider,
                        model=model_spec.model,
                    ),
                ),
                None,
            )

    def translate(self, device: DeviceSpec, dsm: Dict[str, Any], model_spec: ModelSpec) -> TranslationResult:
        """Translate a DSM into CLI without exposing provider token usage.

        This compatibility wrapper is used by pipeline components that only need
        the public TranslationResult. Telemetry-aware callers should prefer
        translate_with_usage.
        """
        result, _usage = self.translate_with_usage(device, dsm, model_spec)
        return result



def _to_error_info(e: Exception, *, where: str, model_spec: ModelSpec) -> ErrorInfo:
    """Convert translator exceptions into the public ErrorInfo schema."""
    if isinstance(e, LLMTransportError):
        t = "transport"
    elif isinstance(e, LLMResponseError):
        t = "response_error"
    elif isinstance(e, LLMJsonParseError):
        t = "json_parse"
    elif isinstance(e, ValidationError):
        t = "schema_validation"
    elif isinstance(e, LLMError):
        # includes "provider not configured"
        t = "provider_not_configured"
    else:
        t = "unknown"

    return ErrorInfo(
        type=t,  # type: ignore[arg-type]
        message=str(e),
        where=where,
        provider=model_spec.provider,
        model=model_spec.model,
        details={"exception": type(e).__name__},
    )