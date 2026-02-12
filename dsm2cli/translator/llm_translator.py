from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any, Dict, Optional

from ..llm.base import LLMRequest
from ..llm.openai_compatible import OpenAICompatibleClient
from ..schemas import DeviceSpec, ModelSpec, TranslationResult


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

    def translate(self, device: DeviceSpec, dsm: Dict[str, Any], model_spec: ModelSpec) -> TranslationResult:
        try:
            user_prompt = _render_template(self._template, device_spec=device, dsm=dsm)

            req = LLMRequest(
                system=self._system,
                user=user_prompt,
                max_tokens=self._max_tokens,
            )

            data = self._llm.generate_json(req, model_spec=model_spec)

            # Validate and normalize according to our schema
            result = TranslationResult.model_validate(data)

            # Enforce hard rule: if status is ok, cli must be non-empty list of strings.
            # (Translator contract says output is only CLI lines; if empty, treat as unsupported.)
            if result.status == "ok" and not result.cli:
                return TranslationResult(status="unsupported", cli=[])

            return result

        except Exception as e:
            if os.getenv("DSM2CLI_DEBUG") == "1":
                print(f"[LLMTranslator] ERROR: {type(e).__name__}: {e}")
            return TranslationResult(status="unsupported", cli=[])

