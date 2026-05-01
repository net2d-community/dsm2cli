"""Deterministic translator implementation for offline tests and demos.

The stub translator produces a small, predictable TranslationResult without
calling external LLM providers. It is useful for validating response contracts,
tests, examples, and environments where provider credentials are unavailable.
"""

from __future__ import annotations

from typing import Any, Dict

from ..schemas import TranslationResult, ModelSpec, DeviceSpec


class StubTranslator:
    """
    Minimal translator stub for local testing.

    Strategy:
    - For UC1/UC2: emits Cisco-like interface block using the interface name in DSM.
    - For UC3: emits an SVI-like config with ip address if present.
    - This is NOT meant to be vendor-correct for all vendors; it's only a pipeline stub.
    """

    def translate(self, device: DeviceSpec, dsm: Dict[str, Any], model_spec: ModelSpec) -> TranslationResult:
        """Return a deterministic translation result for contract validation.
        
        The stub does not attempt vendor-specific correctness. Its purpose is to provide
        a stable translation object so the rest of the pipeline can be exercised without
        external dependencies.
        """
        iface = (dsm.get("interface") or {})
        name = iface.get("name")
        desc = iface.get("description")
        enabled = iface.get("enabled")
        mode = iface.get("mode")
        untagged = iface.get("untagged_vlan") or {}
        tagged_vlans = iface.get("tagged_vlans") or []
        ipv4 = iface.get("ipv4") or {}

        # If mandatory-ish fields missing, fail hard (simulate "unsupported")
        if not name:
            return TranslationResult(status="unsupported", cli=[])

        cli: list[str] = []

        # UC3-ish: has ipv4.address
        if ipv4.get("address") and ipv4.get("prefix_length") is not None:
            cli.append(f"interface {name}")
            if desc:
                cli.append(f" description {desc}")
            # Very rough mask conversion for common /24 only (stub)
            prefix = int(ipv4["prefix_length"])
            mask = "255.255.255.0" if prefix == 24 else "255.255.255.255"
            cli.append(f" ip address {ipv4['address']} {mask}")
            if enabled is True:
                cli.append(" no shutdown")
            elif enabled is False:
                cli.append(" shutdown")
            return TranslationResult(status="ok", cli=cli)

        # UC1/UC2-ish: L2
        cli.append(f"interface {name}")

        if desc:
            cli.append(f" description {desc}")

        if mode == "access":
            cli.append(" switchport mode access")
            if untagged.get("vid") is not None:
                cli.append(f" switchport access vlan {untagged['vid']}")
        elif mode == "tagged":
            cli.append(" switchport mode trunk")
            if untagged.get("vid") is not None:
                cli.append(f" switchport trunk native vlan {untagged['vid']}")
            if tagged_vlans:
                vids = ",".join(str(v["vid"]) for v in tagged_vlans if "vid" in v)
                if vids:
                    cli.append(f" switchport trunk allowed vlan {vids}")
        else:
            # Unknown mode
            return TranslationResult(status="unsupported", cli=[])

        if enabled is True:
            cli.append(" no shutdown")
        elif enabled is False:
            cli.append(" shutdown")

        return TranslationResult(status="ok", cli=cli)
