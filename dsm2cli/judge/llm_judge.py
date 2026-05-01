"""LLM-backed independent semantic assessment stage.

This module renders judge prompts containing the DSM, device metadata, and
generated CLI, sends them to OpenAI-compatible LLM providers, and validates the
returned structured Vote objects.

The judge evaluates semantic adherence under the configured policy. It does not
execute commands, perform formal verification, or modify the generated CLI.
"""

from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from ..llm.base import LLMRequest, LLMTokenUsage
from ..llm.base import LLMError, LLMJsonParseError, LLMResponseError, LLMTransportError
from ..llm.openai_compatible import OpenAICompatibleClient
from ..schemas import DeviceSpec, ErrorInfo, Finding, IncorrectType, ModelSpec, Vote


def _json_pretty(obj: Any) -> str:
    """Serialize judge prompt inputs as stable, human-readable JSON."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False)


def _load_prompt_text(prompt_name: str) -> str:
    """Load a versioned judge prompt from the package prompts directory."""
    prompts_dir = Path(__file__).resolve().parent.parent / "prompts"
    path = prompts_dir / prompt_name
    return path.read_text(encoding="utf-8")


def _number_cli(cli: List[str]) -> str:
    """Render CLI lines with stable line numbers for evidence references."""
    lines = []
    for i, line in enumerate(cli, start=1):
        lines.append(f"{i}: {line}")
    return "\n".join(lines)


def _render_template(
    template: str,
    *,
    judge_role: str,
    device_spec: DeviceSpec,
    dsm: Dict[str, Any],
    cli: List[str],
) -> str:
    """Render the judge prompt with DSM, device metadata, and numbered CLI.
    
    The judge receives both the intended state and the generated commands so it can
    assess semantic adherence. Rendering is deterministic and does not change the DSM
    or CLI.
    """
    rendered = template
    rendered = rendered.replace("{{JUDGE_ROLE}}", judge_role)
    rendered = rendered.replace("{{DEVICE_SPEC}}", _json_pretty(device_spec.model_dump()))
    rendered = rendered.replace("{{DSM_JSON}}", _json_pretty(dsm))
    rendered = rendered.replace("{{CLI_LINES_NUMBERED}}", _number_cli(cli))
    return rendered


class LLMJudge:
    """
    LLM-backed semantic judge (MVP).

    - Uses OpenAICompatibleClient with provider/model from ModelSpec.
    - Uses prompts/judge_v1.txt
    - Expects strict JSON output matching Vote schema.
    - If the judge output is invalid/non-JSON/non-conformant, returns a structural incorrect vote.
    """

    def __init__(
        self,
        *,
        llm_client: Optional[OpenAICompatibleClient] = None,
        prompt_filename: str = "judge_v1.txt",
        system_prompt: str = "You are DSM2CLI-JUDGE.",
        max_tokens: Optional[int] = None,
    ) -> None:
        """Initialize the judge with an LLM client and prompt configuration.
        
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

    def evaluate_with_usage(
        self,
        judge_role: str,
        device: DeviceSpec,
        dsm: Dict[str, Any],
        cli: List[str],
        model_spec: ModelSpec,
    ) -> tuple[Vote, Optional[LLMTokenUsage]]:
        """
        Evaluate a translation and (when available) return token usage from the provider.
        """
        try:
            user_prompt = _render_template(
                self._template,
                judge_role=judge_role,
                device_spec=device,
                dsm=dsm,
                cli=cli,
            )

            req = LLMRequest(
                system=self._system,
                user=user_prompt,
                max_tokens=self._max_tokens,
            )

            res = self._llm.generate_json(req, model_spec=model_spec)
            data = res.data
            usage = res.usage

            # Ensure judge_role is set correctly (don't trust the model)
            data["judge_role"] = judge_role

            vote = Vote.model_validate(data)

            # Contract guardrails (minimal):
            if vote.verdict == "incorrect":
                if not vote.incorrect_types:
                    return (
                        self._structural_failure(
                            judge_role,
                            "Judge returned verdict=incorrect but missing incorrect_types.",
                            error=ErrorInfo(
                                type="contract",
                                message="Judge returned verdict=incorrect but missing incorrect_types.",
                                where=f"judge:{judge_role}",
                                provider=model_spec.provider,
                                model=model_spec.model,
                            ),
                        ),
                        usage,
                    )

            return vote, usage

        except (LLMTransportError, LLMResponseError, LLMJsonParseError, LLMError, ValidationError) as e:
            if os.getenv("DSM2CLI_DEBUG") == "1":
                print(f"[LLMJudge:{judge_role}] ERROR: {type(e).__name__}: {e}")
            return (
                self._structural_failure(
                    judge_role,
                    f"Judge output invalid or evaluation failed: {type(e).__name__}: {e}",
                    error=_to_error_info(e, where=f"judge:{judge_role}", model_spec=model_spec),
                ),
                None,
            )

        except Exception as e:
            if os.getenv("DSM2CLI_DEBUG") == "1":
                print(f"[LLMJudge:{judge_role}] ERROR: {type(e).__name__}: {e}")
            return (
                self._structural_failure(
                    judge_role,
                    f"Judge output invalid or evaluation failed: {type(e).__name__}: {e}",
                    error=ErrorInfo(
                        type="unknown",
                        message=f"Unexpected judge failure: {type(e).__name__}: {e}",
                        where=f"judge:{judge_role}",
                        provider=model_spec.provider,
                        model=model_spec.model,
                    ),
                ),
                None,
            )

    def evaluate(
        self,
        judge_role: str,
        device: DeviceSpec,
        dsm: Dict[str, Any],
        cli: List[str],
        model_spec: ModelSpec,
    ) -> Vote:
        """Evaluate generated CLI without exposing provider token usage.
        
        This compatibility wrapper is used by pipeline components that only need a Vote
        object. Telemetry-aware callers should prefer evaluate_with_usage.
        """
        vote, _usage = self.evaluate_with_usage(judge_role, device, dsm, cli, model_spec)
        return vote

    def _structural_failure(self, judge_role: str, details: str, *, error: Optional[ErrorInfo] = None) -> Vote:
        """Build a structured incorrect vote for judge-side failures.
        
        This keeps malformed provider output, transport errors, and schema violations
        visible in the same artifact model used for normal votes.
        """
        return Vote(
            judge_role=judge_role,
            verdict="incorrect",
            incorrect_types=["structural"],
            findings=[
                Finding(
                    type="structural",
                    dsm_path="*",
                    details=details,
                )
            ],
            error=error,
        )


def _to_error_info(e: Exception, *, where: str, model_spec: ModelSpec) -> ErrorInfo:
    """Convert judge exceptions into the public ErrorInfo schema."""
    if isinstance(e, LLMTransportError):
        t = "transport"
    elif isinstance(e, LLMResponseError):
        t = "response_error"
    elif isinstance(e, LLMJsonParseError):
        t = "json_parse"
    elif isinstance(e, ValidationError):
        t = "schema_validation"
    elif isinstance(e, LLMError):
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
