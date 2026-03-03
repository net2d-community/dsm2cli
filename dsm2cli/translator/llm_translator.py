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
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False)


def _load_prompt_text(prompt_name: str) -> str:
    prompts_dir = Path(__file__).resolve().parent.parent / "prompts"
    path = prompts_dir / prompt_name
    return path.read_text(encoding="utf-8")


def _render_template(template: str, *, device_spec: DeviceSpec, dsm: Dict[str, Any]) -> str:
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
        self._llm = llm_client or OpenAICompatibleClient()
        self._template = _load_prompt_text(prompt_filename)
        self._system = system_prompt
        self._max_tokens = max_tokens

    def translate_with_usage(
        self, device: DeviceSpec, dsm: Dict[str, Any], model_spec: ModelSpec
    ) -> tuple[TranslationResult, Optional[LLMTokenUsage]]:
        """
        Translate DSM -> CLI and (when available) return token usage from the provider.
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
        result, _usage = self.translate_with_usage(device, dsm, model_spec)
        return result



def _to_error_info(e: Exception, *, where: str, model_spec: ModelSpec) -> ErrorInfo:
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