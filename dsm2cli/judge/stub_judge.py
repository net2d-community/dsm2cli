"""Deterministic judge implementation for offline tests and demos.

The stub judge evaluates simple contract-level expectations without calling
external LLM providers. It is intended for tests, examples, and demonstration
flows where semantic assessment behavior must remain predictable.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ..schemas import DeviceSpec, ModelSpec, Vote, Finding, EvidenceMapItem


def _flatten_paths(obj: Any, prefix: str = "") -> List[Tuple[str, Any]]:
    """
    Flatten DSM dict into (dsm_path, expected_value) leaf pairs.
    Leaves are any non-dict values, including lists.
    """
    items: List[Tuple[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}.{k}" if prefix else k
            items.extend(_flatten_paths(v, path))
    else:
        items.append((prefix, obj))
    return items


class StubJudge:
    """
    Minimal judge stub for local testing.

    This does NOT parse vendor CLI properly. It just checks for basic string presence:
    - omission: expected value not found anywhere in CLI lines
    - divergence: for a few known fields, detects simple mismatch (e.g., VLAN vid)
    - structural: if CLI contains the literal string "INVALID" or "SYNTAX_ERROR"
    """

    def evaluate(
        self,
        judge_role: str,
        device: DeviceSpec,
        dsm: Dict[str, Any],
        cli: List[str],
        model_spec: ModelSpec,
    ) -> Vote:
        """Return a deterministic vote for contract validation.
        
        The stub is not a substitute for independent semantic assessment by LLM
        evaluators. It exists to exercise the response structure and aggregation flow in
        offline or test scenarios.
        """
        cli_joined = "\n".join(cli)

        # Structural sentinel (for testing)
        if "INVALID" in cli_joined or "SYNTAX_ERROR" in cli_joined:
            return Vote(
                judge_role=judge_role,
                verdict="incorrect",
                incorrect_types=["structural"],
                findings=[
                    Finding(
                        type="structural",
                        dsm_path="*",
                        details="CLI contains a structural error sentinel (INVALID/SYNTAX_ERROR).",
                    )
                ],
            )

        findings: List[Finding] = []
        incorrect_types: set[str] = set()
        evidence: List[EvidenceMapItem] = []

        # Leaf requirements from DSM
        leaves = _flatten_paths(dsm)

        for path, expected in leaves:
            # We only attempt evidence for scalar-ish values
            expected_str = str(expected)

            # Naive: consider a requirement satisfied if expected string appears in any CLI line
            line_num = None
            for idx, line in enumerate(cli, start=1):
                if expected_str in line:
                    line_num = idx
                    break

            if line_num is not None:
                evidence.append(EvidenceMapItem(dsm_path=path, expected=expected, cli_line=line_num))
                continue

            # Special-case: VLAN divergence detection (very naive)
            if path.endswith(".untagged_vlan.vid"):
                # If CLI has "vlan <number>" but not the expected one, treat divergence.
                # Else omission.
                has_vlan_any = any("vlan " in line for line in cli)
                if has_vlan_any:
                    incorrect_types.add("divergence")
                    findings.append(
                        Finding(
                            type="divergence",
                            dsm_path=path,
                            details=f"Expected VLAN {expected_str} not found in CLI; another VLAN may be configured.",
                        )
                    )
                else:
                    incorrect_types.add("omission")
                    findings.append(
                        Finding(
                            type="omission",
                            dsm_path=path,
                            details=f"Expected value {expected_str} not explicitly present in CLI.",
                        )
                    )
                continue

            # Default: omission
            incorrect_types.add("omission")
            findings.append(
                Finding(
                    type="omission",
                    dsm_path=path,
                    details=f"Expected value {expected_str} not explicitly present in CLI.",
                )
            )

        if findings:
            return Vote(
                judge_role=judge_role,
                verdict="incorrect",
                incorrect_types=sorted(list(incorrect_types)),
                findings=findings,
                evidence_map=evidence if evidence else None,
            )

        return Vote(
            judge_role=judge_role,
            verdict="correct",
            evidence_map=evidence if evidence else None,
        )
